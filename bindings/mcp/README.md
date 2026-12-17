# QNative for AI agents: an MCP server

An MCP server ([Model Context Protocol](https://modelcontextprotocol.io)) whose tools are the QNative functions. An
AI agent (Claude, ChatGPT, Cursor, VS Code, ...) runs quantum circuits, finds the lowest energy of a molecule with
VQE, evolves spins in time, and solves yes/no optimization problems with QAOA by calling them. Ask it "choose two
of these four projects with the most value" or "what is the ground-state energy of H2", and it writes the quantum
program, runs it and explains the answer.

Everything runs on your computer, on libqarm compiled to WebAssembly: an exact simulator of a quantum computer.
Nothing is sent anywhere. It needs Node.js 18 or later and nothing else.

## Install

Download [qnative-mcp.zip](https://github.com/quantag/qnative-releases/releases/latest/download/qnative-mcp.zip) and unzip
it into a folder of your own. Then add the server to your agent, with the full path of `server.mjs`:

**Claude Code**

```
claude mcp add qnative -- node /path/to/qnative-mcp/server.mjs
```

**Claude Desktop**: in `claude_desktop_config.json` (Settings > Developer > Edit Config), then restart Claude:

```json
{
  "mcpServers": {
    "qnative": { "command": "node", "args": ["/path/to/qnative-mcp/server.mjs"] }
  }
}
```

On Windows the path is like `"C:\\Users\\you\\qnative-mcp\\server.mjs"`.

**Cursor** (`~/.cursor/mcp.json`) takes the same `mcpServers` entry. **VS Code** (`.vscode/mcp.json`):

```json
{ "servers": { "qnative": { "type": "stdio", "command": "node", "args": ["/path/to/qnative-mcp/server.mjs"] } } }
```

Other MCP clients: the command is `node /path/to/qnative-mcp/server.mjs`, over stdio. From this repository the
server runs as it is: `node bindings/mcp/server.mjs` (it finds libqarm in `bindings/js`).

## The tools

| tool | what it does | QNative function |
| --- | --- | --- |
| `quantum_circuit` | runs a circuit many times and counts each outcome; `oracle` gives the values of f for its `oracle` and `phase` lines | `QCOUNTS` |
| `quantum_random` | random numbers from measured qubits | `QRAND` |
| `quantum_energy` | the energy (expectation value) of the state a circuit prepares | `QENERGY` |
| `quantum_vqe` | the lowest energy of a Hamiltonian, with its parameters (VQE) | `QVQE` |
| `quantum_evolve` | an observable over time under a Hamiltonian | `QEVOLVE` |
| `quantum_optimize` | the yes/no choice with the lowest cost (QAOA); with names for the bits, and up to 16 bits checked against every choice | `QAOA` |
| `quantum_molecule` | a molecule from its atoms' positions: Hartree-Fock, its Hamiltonian on qubits, and its energy by VQE with UCCSD (up to 12 qubits; an active space for more) | `QMOLECULE`, `QUCCSD`, `QVQE` |
| `qnative_info` | the version | `QNATIVE` |

The resource `qnative://guide` explains the circuit, Hamiltonian and cost language to the agent, with examples. A
tool's result is a line for people and the same as JSON (`structuredContent`).

Things to ask an agent:

- "Make a Bell pair and show me the counts. Now a GHZ state of 5 qubits."
- "Find the ground-state energy of the hydrogen molecule with VQE." (−1.137306 Hartree)
- "I have four projects worth 5, 4, 3 and 6 and can do exactly two. Which ones? Website and Shop can't be done together."
- "Split these 8 delivery weights between two vans as evenly as possible."
- "Show how a spin chain's magnetization changes after a field is switched on."

## Over HTTP

```
node server.mjs --http 8765            # http://127.0.0.1:8765/mcp
node server.mjs --http 8765 --host 0.0.0.0
```

The same tools over MCP's HTTP transport (JSON responses), for clients that connect to a URL. It listens on this
computer only unless `--host` says otherwise; a web page's request (another origin) is refused. To offer it on the
internet, put it behind HTTPS and an authentication of your own.

## What it is

The tools are the functions of QNative's Excel add-in and PostgreSQL extension, with the same arguments and
results (`bindings/core`), on the `exact` simulator. Problems of the size an agent sends here are solved faster
by ordinary computers; the point is to see how a question becomes a quantum program. The same programs run on IBM
Quantum hardware with the Excel add-in (Windows), the PostgreSQL extension or libqarm:
[docs.qnative.site](https://docs.qnative.site/).

`tests/test_mcp.py` checks the server over stdio and HTTP, and `packaging/build_mcp.py` makes the zip of a release.
