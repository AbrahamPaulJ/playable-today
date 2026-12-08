#!/bin/sh
# Weekly Claude usage (this account), as the budget rule in PLAN.md reads it. Prints the "Current week" lines.
MSYS_NO_PATHCONV=1 claude -p "/usage" 2>/dev/null | grep -i "current week\|current session"
