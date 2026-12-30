#!/usr/bin/env python3
"""Checks the `bank` program with random statements, written in all formats by this script.

Usage: scripts/test-cli.py build/bank [SCHEMA_DIRECTORY]    (with schemas: needs the Python package lxml)

With a directory that holds camt.053.001.02.xsd and camt.053.001.08.xsd, the statements of this script
are first checked themselves.
"""
import csv
import datetime
import decimal
import json
import pathlib
import random
import subprocess
import sys
import tempfile
import time
import zipfile
from xml.sax.saxutils import escape

PROGRAM = str(pathlib.Path(sys.argv[1]).resolve())
SCHEMAS = {}
if len(sys.argv) > 2:
    from lxml import etree
    SCHEMAS = {v: etree.XMLSchema(etree.parse(str(pathlib.Path(sys.argv[2]) / f"camt.053.001.{v}.xsd"))) for v in ("02", "08")}
random.seed(1)
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print(f"FAIL {name} {str(detail)[:900]}")


def run(*args):
    return subprocess.run([PROGRAM, *map(str, args)], capture_output=True, text=True, timeout=60)


def words(most, alphabet="abcdefg XYZ äöüß é ,;&<>\"'/-. 0123"):
    return " ".join("".join(random.choice(alphabet) for _ in range(random.randint(1, most))).split()) or "x"


def german_iban():
    account = f"{random.randrange(10**18):018}"
    return f"DE{98 - int(account + '131400') % 97:02}{account}"


def money(cents):
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02}"


def statement(bookings):
    """Random bookings, each with one or more payments. The first number of a payment is in cents."""
    start = datetime.date(2026, 12, 20)
    out = []
    for n in range(bookings):
        sign = random.choice([1, -1])
        day = start + datetime.timedelta(days=random.randrange(20))
        reversal = random.random() < 0.1
        payments = [{
            "cents": sign * random.randrange(1, 10**random.randint(2, 9)), "name": words(50), "account": german_iban(), "bic": "COBADEFFXXX",
            "text": words(100), "end_to_end_id": random.choice(["", f"E-{n}-{i}"]), "mandate": random.choice(["", f"M-{n}"]),
        } for i in range(random.choice([1, 1, 1, 3]))]
        out.append({"date": day, "value_date": day + datetime.timedelta(days=random.randrange(-3, 4)), "reversal": reversal, "payments": payments, "ref": f"B{n}"})
    return {"account": german_iban(), "opening": random.randrange(-10**7, 10**7), "bookings": out}


def side(cents):
    return "DBIT" if cents < 0 else "CRDT"


def camt(s, version):
    new = version == "08"
    party = (lambda tag, name: f"<{tag}><Pty><Nm>{escape(name)}</Nm></Pty></{tag}>") if new else (lambda tag, name: f"<{tag}><Nm>{escape(name)}</Nm></{tag}>")

    def balance(code, cents):
        return (f"<Bal><Tp><CdOrPrtry><Cd>{code}</Cd></CdOrPrtry></Tp><Amt Ccy=\"EUR\">{money(abs(cents))}</Amt>"
                f"<CdtDbtInd>{side(cents)}</CdtDbtInd><Dt><Dt>2026-12-30</Dt></Dt></Bal>")

    def payment(p, reversal):
        who, us = ("Dbtr", "Cdtr") if (p["cents"] > 0) != reversal else ("Cdtr", "Dbtr")
        amount = f"<Amt Ccy=\"EUR\">{money(abs(p['cents']))}</Amt>"
        mandate = f"<MndtId>{p['mandate']}</MndtId>" if p["mandate"] else ""
        first, second = party(who, p["name"]) + f"<{who}Acct><Id><IBAN>{p['account']}</IBAN></Id></{who}Acct>", party(us, "Own name")
        cut = min(70, len(p["text"]))
        while cut < len(p["text"]) and p["text"][cut] != " ":
            cut += 1
        lines = "".join(f"<Ustrd>{escape(t.strip())}</Ustrd>" for t in (p["text"][:cut], p["text"][cut:]) if t.strip())
        return (f"<TxDtls><Refs><EndToEndId>{p['end_to_end_id'] or 'NOTPROVIDED'}</EndToEndId>{mandate}</Refs>"
                + (f"{amount}<CdtDbtInd>{side(p['cents'])}</CdtDbtInd>" if new else f"<AmtDtls><TxAmt>{amount}</TxAmt></AmtDtls>")
                + f"<RltdPties>{first + second if who == 'Dbtr' else second + first}</RltdPties>"
                f"<RltdAgts><{who}Agt><FinInstnId><{'BICFI' if new else 'BIC'}>{p['bic']}</{'BICFI' if new else 'BIC'}></FinInstnId></{who}Agt></RltdAgts>"
                f"<RmtInf>{lines}</RmtInf></TxDtls>")

    out, total = "", s["opening"]
    for b in s["bookings"]:
        cents = sum(p["cents"] for p in b["payments"])
        total += cents
        out += (f"<Ntry><Amt Ccy=\"EUR\">{money(abs(cents))}</Amt><CdtDbtInd>{side(cents)}</CdtDbtInd>"
                + (f"<RvslInd>true</RvslInd>" if b["reversal"] else "") + ("<Sts><Cd>BOOK</Cd></Sts>" if new else "<Sts>BOOK</Sts>")
                + (f"<BookgDt><DtTm>{b['date']}T10:00:00+01:00</DtTm></BookgDt>" if new else f"<BookgDt><Dt>{b['date']}</Dt></BookgDt>")
                + f"<ValDt><Dt>{b['value_date']}</Dt></ValDt><AcctSvcrRef>{b['ref']}</AcctSvcrRef>"
                "<BkTxCd><Domn><Cd>PMNT</Cd><Fmly><Cd>RCDT</Cd><SubFmlyCd>ESCT</SubFmlyCd></Fmly></Domn></BkTxCd>"
                f"<NtryDtls>{''.join(payment(p, b['reversal']) for p in b['payments'])}</NtryDtls></Ntry>")
    return (f"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<Document xmlns=\"urn:iso:std:iso:20022:tech:xsd:camt.053.001.{version}\"><BkToCstmrStmt>"
            f"<GrpHdr><MsgId>M1</MsgId><CreDtTm>2026-12-30T10:00:00</CreDtTm></GrpHdr><Stmt><Id>S1</Id><CreDtTm>2026-12-30T10:00:00</CreDtTm>"
            f"<Acct><Id><IBAN>{s['account']}</IBAN></Id><Ccy>EUR</Ccy></Acct>{balance('OPBD', s['opening'])}{balance('CLBD', total)}{out}</Stmt></BkToCstmrStmt></Document>").encode()


def mt940(s):
    """Every payment is a booking of its own here."""
    def balance(tag, cents):
        return f":{tag}:{'D' if cents < 0 else 'C'}261230EUR{money(abs(cents)).replace('.', ',')}"

    def pieces(text, codes):
        # Like the banks: cut after 27 characters, the blank at the end of a piece is lost.
        return "".join(f"?{c}{text[i * 27:i * 27 + 27].rstrip()}" for i, c in enumerate(codes) if text[i * 27:].strip())

    lines, total = [":20:STARTUMS", f":25:{s['account']}", ":28C:1/1", balance("60F", s["opening"])], s["opening"]
    for b in s["bookings"]:
        for p in b["payments"]:
            total += p["cents"]
            mark = {(True, False): "C", (False, False): "D", (False, True): "RC", (True, True): "RD"}[p["cents"] > 0, b["reversal"]]
            lines.append(f":61:{b['value_date']:%y%m%d}{b['date']:%m%d}{mark}{money(abs(p['cents'])).replace('.', ',')}NTRFNONREF//{b['ref']}")
            codes, purpose = [*range(20, 30), 60, 61, 62, 63], ""
            for keyword, value in (("EREF+", p["end_to_end_id"] or "NOTPROVIDED"), ("MREF+", p["mandate"]), ("SVWZ+", p["text"])):
                if value:
                    part = pieces(keyword + value, codes)
                    purpose += part
                    codes = codes[part.count("?"):]
            text = f"166?00BOOKING?10931{purpose}?30{p['bic']}?31{p['account']}{pieces(p['name'], [32, 33])}"
            lines += [(":86:" if i == 0 else "") + text[i:i + 65] for i in range(0, len(text), 65)]
    return "\r\n".join(lines + [balance("62F", total), "-", ""]).encode("utf-8")


def expected(s, booking_per_payment=False):
    out = []
    for n, b in enumerate(s["bookings"], 1):
        for p in b["payments"]:
            out.append({"date": str(b["date"]), "value_date": str(b["value_date"]), "amount": money(p["cents"]), "reversal": "yes" if b["reversal"] else "", "bank_reference": b["ref"],
                        "booking": str(len(out) + 1 if booking_per_payment else n), **{k: p[k] for k in ("name", "account", "bic", "text", "end_to_end_id", "mandate")}})
    return out


def compare(name, got, want):
    check(f"{name}: number of payments", len(got) == len(want), f"{len(got)} != {len(want)}")
    for g, w in zip(got, want):
        wrong = {k: (g[k], v) for k, v in w.items() if g[k] != v}
        check(name, not wrong, wrong)


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    out = tmp / "out.json"
    for i in range(25):
        s = statement(random.randint(1, 20))
        for version in ("02", "08"):
            data = camt(s, version)
            if SCHEMAS:
                check("this script writes good statements", SCHEMAS[version].validate(etree.fromstring(data)), SCHEMAS[version].error_log)
            (tmp / "s.xml").write_bytes(data)
            r = run("convert", tmp / "s.xml", "--output", out, "--force")
            check(f"camt {version}", r.returncode == 0, r.stderr)
            compare(f"camt {version}", json.loads(out.read_text()), expected(s))
        (tmp / "s.sta").write_bytes(mt940(s))
        r = run("convert", tmp / "s.sta", "--output", out, "--force")
        check("mt940", r.returncode == 0, r.stderr)
        compare("mt940", json.loads(out.read_text()), expected(s, True))

    with zipfile.ZipFile(tmp / "s.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp / "s.xml", "one.xml")
        z.write(tmp / "s.sta", "two.sta")
    table = tmp / "out.csv"
    r = run("convert", tmp / "s.zip", "--output", table, "--decimal-comma")
    rows = list(csv.DictReader(open(table, newline="", encoding="utf-8"), delimiter=";"))
    want = expected(s) + expected(s)
    check("zip and csv", r.returncode == 0 and [(x["Date"], x["Amount"].replace(",", "."), x["Name"], x["Text"], x["End-to-end ID"]) for x in rows]
          == [(w["date"], w["amount"], w["name"], w["text"], w["end_to_end_id"]) for w in want], r.stderr)
    before = table.read_bytes()
    r = run("convert", tmp / "s.sta", "--output", table)
    check("no silent replacement", r.returncode == 2 and "--force" in r.stderr and table.read_bytes() == before, r.stderr)
    r = run("show", tmp / "s.sta")
    check("show", r.returncode == 0 and s["account"] in r.stdout and "closing balance" in r.stdout, r.stdout)

    (tmp / "bad.sta").write_bytes((tmp / "s.sta").read_bytes().replace(b":62F:C", b":62F:D") if b":62F:C" in (tmp / "s.sta").read_bytes() else (tmp / "s.sta").read_bytes().replace(b":62F:D", b":62F:C"))
    r = run("show", tmp / "bad.sta")
    check("a wrong balance is a warning", r.returncode == 1 and "do not lead to the closing balance" in r.stderr, r.stderr)
    (tmp / "text.txt").write_text("hello")
    for name, args in [("no statement", ["show", tmp / "text.txt"]), ("missing file", ["show", tmp / "missing.xml"]), ("unknown output", ["convert", tmp / "s.sta", "--output", tmp / "x.pdf"])]:
        r = run(*args)
        check(name, r.returncode == 2 and r.stderr.startswith("bank: "), r.stderr)

    big = statement(20000)
    for name, data in (("big.xml", camt(big, "08")), ("big.sta", mt940(big))):
        (tmp / name).write_bytes(data)
        start = time.monotonic()
        r = run("convert", tmp / name, "--output", out, "--force")
        seconds = time.monotonic() - start
        check(f"{name} with 20000 bookings", r.returncode == 0 and seconds < 20, f"{seconds:.1f} s {r.stderr}")
        print(f"{name}: {len(data) / 1e6:.0f} MB in {seconds:.1f} s")

print(f"{passed} checks passed, {failed} failed")
sys.exit(1 if failed else 0)
