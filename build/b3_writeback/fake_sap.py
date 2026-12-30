"""A fake SAP staging table with a flaky network. Provided - do not edit."""


class FlakyStaging:
    """write(key, record) stores one row per idempotency key.

    fail_before: the first N calls raise TimeoutError and store NOTHING.
    lose_ack_on: on these call numbers the row IS stored but TimeoutError is still raised
                 (the acknowledgement was lost) - the dangerous case.
    """

    def __init__(self, fail_before=0, lose_ack_on=()):
        self.fail_before = fail_before
        self.lose_ack_on = set(lose_ack_on)
        self.calls = 0
        self.rows = {}

    def write(self, key, record):
        self.calls += 1
        if self.calls <= self.fail_before:
            raise TimeoutError("no response")
        stored = key in self.rows
        self.rows.setdefault(key, dict(record))
        if self.calls in self.lose_ack_on:
            raise TimeoutError("acknowledgement lost")
        return "DUPLICATE_IGNORED" if stored else "OK"
