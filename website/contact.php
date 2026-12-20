<?php
/*
 * Contact form of qnative.site: appends each message as one CSV row to a file on this server.
 *
 * Where the file goes (first that works):
 *   1. the folder in the environment variable QNATIVE_CONTACT_DIR (set it in the web server config);
 *   2. ../qnative-contact/ next to the web root, so it is never served;
 *   3. _messages/ inside the web root, closed by .htaccess (Apache) and skipped by the deploy's rsync --delete.
 * The file is messages.csv: time (UTC), first name, last name, email, message, IP, user agent.
 *
 * Spam protection: a hidden honeypot field, a minimum fill time, same-site Origin, size limits
 * and at most 5 messages per IP per hour.
 */

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');

function reply($code, $ok, $error = '') {
    http_response_code($code);
    echo json_encode($ok ? ['ok' => true] : ['ok' => false, 'error' => $error]);
    exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Allow: POST');
    reply(405, false, 'POST only');
}

// Only accept posts from our own pages.
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '') {
    $host = parse_url($origin, PHP_URL_HOST) ?: '';
    $self = preg_replace('/:\d+$/', '', $_SERVER['HTTP_HOST'] ?? '');
    if (strcasecmp($host, $self) !== 0) reply(403, false, 'Forbidden');
}

// Read JSON or a normal form post.
$raw = file_get_contents('php://input', false, null, 0, 20000);
$in = json_decode($raw, true);
if (!is_array($in)) $in = $_POST;

function field($in, $name, $max) {
    $v = isset($in[$name]) && is_string($in[$name]) ? trim($in[$name]) : '';
    $v = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $v);   // control chars, keep \t \n \r
    return mb_substr($v, 0, $max, 'UTF-8');
}

$first   = field($in, 'firstName', 100);
$last    = field($in, 'lastName', 100);
$email   = field($in, 'email', 200);
$message = field($in, 'message', 5000);
$trap    = field($in, 'website', 200);          // honeypot: people never see this field
$elapsed = isset($in['elapsed']) ? (int)$in['elapsed'] : 0;   // ms between page load and submit

// Bots: pretend success, store nothing.
if ($trap !== '' || ($elapsed > 0 && $elapsed < 3000)) reply(200, true);

if (mb_strlen($first) < 2 || mb_strlen($last) < 2 || mb_strlen($message) < 10
    || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
    reply(422, false, 'Invalid input');
}

// Pick the storage folder.
function prepare_dir($dir, $inside_webroot) {
    if ($dir === '') return false;
    if (!is_dir($dir) && !@mkdir($dir, 0770, true)) return false;
    if (!is_writable($dir)) return false;
    if ($inside_webroot) {
        if (!file_exists("$dir/.htaccess")) @file_put_contents("$dir/.htaccess", "Require all denied\n");
        if (!file_exists("$dir/index.html")) @file_put_contents("$dir/index.html", '');
    }
    return $dir;
}
$dir = prepare_dir(getenv('QNATIVE_CONTACT_DIR') ?: '', false)
    ?: prepare_dir(dirname(__DIR__) . '/qnative-contact', false)
    ?: prepare_dir(__DIR__ . '/_messages', true);
if (!$dir) {
    error_log('qnative contact form: no writable folder for messages');
    reply(500, false, 'Storage unavailable');
}

$ip = $_SERVER['REMOTE_ADDR'] ?? '';

// Rate limit: 5 messages per IP per hour (hashed IPs, no other data).
$rlFile = "$dir/ratelimit.json";
$rl = @json_decode(@file_get_contents($rlFile), true) ?: [];
$now = time();
foreach ($rl as $k => $times) {
    $rl[$k] = array_values(array_filter($times, function ($t) use ($now) { return $t > $now - 3600; }));
    if (!$rl[$k]) unset($rl[$k]);
}
$key = hash('sha256', $ip . '|qnative-contact');
if (count($rl[$key] ?? []) >= 5) reply(429, false, 'Too many messages, please try later');
$rl[$key][] = $now;
@file_put_contents($rlFile, json_encode($rl), LOCK_EX);

// Neutralise spreadsheet formulas when the CSV is opened in Excel.
function cell($v) { return preg_match('/^[=+\-@\t\r]/', $v) ? "'" . $v : $v; }

$file = "$dir/messages.csv";
$new = !file_exists($file);
$fh = @fopen($file, 'ab');
if (!$fh) reply(500, false, 'Storage unavailable');
flock($fh, LOCK_EX);
if ($new) {
    fwrite($fh, "\xEF\xBB\xBF");   // UTF-8 BOM so Excel shows umlauts and Cyrillic correctly
    fputcsv($fh, ['time_utc', 'first_name', 'last_name', 'email', 'message', 'ip', 'user_agent']);
}
fputcsv($fh, array_map('cell', [
    gmdate('Y-m-d H:i:s'), $first, $last, $email, $message, $ip,
    mb_substr($_SERVER['HTTP_USER_AGENT'] ?? '', 0, 300, 'UTF-8'),
]));
fflush($fh);
flock($fh, LOCK_UN);
fclose($fh);
@chmod($file, 0660);

reply(200, true);
