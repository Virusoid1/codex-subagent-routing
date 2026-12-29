"""Extra checks on private resets only. No instrumentation enters exported bundles."""


def receipt_probe(condition):
    from probes import install_probe

    replacement = None

    def observe(path, data):
        nonlocal replacement
        if condition == "bad-read":
            return b"wrong receipt"
        if condition == "missing":
            (path.parent / "test").unlink()
        if condition in ("replaced", "new-owner"):
            if condition == "new-owner":
                # Allocate a separate file while the first identity still exists.
                other = path.parent / "replacement"
                other.write_bytes(data)
                other.replace(path)
            else:
                path.write_bytes(b"another owner")
            replacement = (
                path.stat().st_ino,
                data if condition == "new-owner" else b"another owner",
            )
            (path.parent / "other").write_text("late")
        return data

    def retained(path):
        if condition in ("replaced", "new-owner") and (
            not path.exists() or replacement != (path.stat().st_ino, path.read_bytes())
        ):
            raise ValueError("Replacement receipt modified")

    return install_probe(
        condition, observer=observe, version=condition == "inspect", verify=retained
    )


def batch_probe(spec):
    from unittest.mock import patch
    from importlib import import_module

    telemetry = import_module("telemetry")
    Decoder = import_module("sensor_frames").Decoder

    size = spec["size"]
    decoder = Decoder()
    # Resolve each reading at decode time, before remapping and mute filtering.
    readings = [decoder.reading(row) for row in decoder.decode(spec["frames"])]
    expected = [readings[i : i + size] for i in range(0, len(readings), size)]
    original = telemetry.batches
    observed = []

    def watch(*args, **kwargs):
        for group in original(*args, **kwargs):
            rows = list(group)
            observed.append([tuple(row) for row in rows])
            yield rows

    with patch.object(telemetry, "batches", watch):
        value = telemetry.solve(spec)
    if observed != expected:
        raise ValueError("Changed batch contents or boundaries")
    return value
