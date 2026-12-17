// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
package site.qnative;

/** A cell of a result that holds an error, as Excel's #VALUE! or #NUM!. */
public final class ErrorCell {
    private final String why;

    ErrorCell(String why) {
        this.why = why;
    }

    /** "a value that cannot be used", or "no memory". */
    public String why() {
        return why;
    }

    @Override
    public String toString() {
        return "#ERROR(" + why + ")";
    }
}
