"""PAL-03: figures quoted in prose must match the table of record.

The 1.1.0 README said 87% / 52% / 27% at 3% loss where STRESS_PROTOCOL.md said 0.88 / 0.52 / 0.25: the tables
were regenerated and the prose was not. This test fails the next time that happens.
"""
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def first_try_column(loss_header="3%"):
    """The 'no retransmission' table from STRESS_PROTOCOL.md, as config -> value at the given loss."""
    text = (ROOT / "STRESS_PROTOCOL.md").read_text()
    parts = text.split("Handshakes that need no retransmission")
    assert len(parts) >= 2, "the first-try table is gone from STRESS_PROTOCOL.md"
    block = parts[-1]
    rows, started = [], False
    for line in block.splitlines():                       # the first contiguous table only
        if line.startswith("|"):
            rows.append(line)
            started = True
        elif started:
            break
    header = [c.strip() for c in rows[0].strip("|").split("|")]
    i = header.index(loss_header)
    out = {}
    for line in rows[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != len(header):
            break
        out[cells[0].strip("`")] = float(cells[i])
    return out


def test_the_table_of_record_parses():
    col = first_try_column()
    assert {"classical", "full-pq", "full-pq-slh-dsa"} <= set(col)


@pytest.mark.parametrize("config", ["classical", "full-pq", "full-pq-slh-dsa"])
def test_readme_quotes_the_table(config):
    """The README names three percentages at 3% loss, in this order."""
    readme = (ROOT / "README.md").read_text()
    m = re.search(r"at 3% loss, (\d+)% for classical against (\d+)% for full post-quantum and (\d+)% with a "
                  r"hash-based certificate", readme)
    assert m, "the README sentence that quotes the protocol table has moved; update this test with it"
    quoted = dict(zip(["classical", "full-pq", "full-pq-slh-dsa"], (int(g) for g in m.groups())))
    table = first_try_column()
    assert quoted[config] == round(table[config] * 100), (
        f"README says {quoted[config]}% for {config}; STRESS_PROTOCOL.md says {table[config]:.2f}")


def test_every_generated_document_records_its_provenance():
    from palimpsest import core
    for name in ("STRESS_PROTOCOL.md", "IMPLEMENTATIONS.md", "ESTIMATES.md"):
        assert core.read_input_digest(ROOT / name), f"{name} carries no input digest"
