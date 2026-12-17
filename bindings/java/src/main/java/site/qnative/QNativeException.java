// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

/** A call that could not run: the reason, as the Excel add-in and the SQL extension give it. */
public class QNativeException extends RuntimeException {
    private static final long serialVersionUID = 1L;

    public QNativeException(String message) {
        super(message);
    }
}
