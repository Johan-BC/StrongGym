#!/usr/bin/env python3
"""
Regel: goMember-aktiviteter (hold) der ikke er brugt i 2 måneder.

Ejerens ønske: "hvis en holdtype ikke er brugt i 2 måneder, skal jeg gøres
opmærksom på det og tage stilling til om det skal slettes eller gøres inaktiv."

Koden sletter eller ændrer ALDRIG noget i goMember. Den finder kun de
aktiviteter, der ikke er brugt, og fortæller det. Ejeren beslutter og udfører
selv i goMember; beslutningen skrives (af Claude) i holdtype_beslutninger.json.

Enheden er goMember-aktiviteten (det er den, der kan slettes/gøres inaktiv),
vist grupperet pr. holdtype. Er alle aktiviteter i en holdtype ubrugte, siges
det om hele holdtypen.

"Ikke brugt i 2 måneder" = intet hold, der er afholdt (klassifikation
"afholdt" eller "nul" i deltagelse.json - dvs. ikke aflyst og ikke taget ud af
serien; for rengøring/ungeenhed: ikke aflyst/udeladt) de seneste 60 dage, OG
intet planlagt, ikke-aflyst hold i holdplanen fra i dag og frem. Aktiviteter
oprettet for under 60 dage siden springes over.

Aktiviteter, der kun findes i gamle data og ikke længere i /api/activity,
nævnes én gang som information ("findes ikke længere i goMember").

Modulet har også rytmen for opmærksomhedspunkter (planlaeg): nye punkter
skrives én gang som "ny", uløste punkter højst hver 30. dag som "påmindelse".

    python3 ubrugte.py            # vis listen ud fra de gemte filer (offline, ingen kald)
    python3 ubrugte.py --dato 2027-01-10   # regn en anden dato som "i dag"

Ingen persondata: kun aktivitetsnavne, holdtyper, datoer og antal hold.
"""
import collections
import datetime as dt
import glob
import json
import os
import sys

GRAENSE_DAGE = 60          # "2 måneder"
PAAMIND_DAGE = 30          # påmindelse højst hver 30. dag pr. punkt
BRUGT_KLASSER = {"afholdt", "nul"}
IKKE_AFHOLDT_STATUS = {"cancelled", "excluded"}
BESLUTNINGER = ("behold", "fjernes")
MDR = ["januar", "februar", "marts", "april", "maj", "juni", "juli", "august", "september",
       "oktober", "november", "december"]
UGEDAG = ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"]

BESLUTNINGER_FIL = "holdtype_beslutninger.json"
TILSTAND_FIL = "opmaerksomhed_tilstand.json"


def dansk_dato(d):
    if not d:
        return "?"
    d = dt.date.fromisoformat(d[:10]) if isinstance(d, str) else d
    return f"{d.day}. {MDR[d.month - 1]} {d.year}"


def _load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _brugt_raekke(r):
    """Tæller rækken i deltagelse.json som et hold, der er brugt (afholdt)?"""
    if r.get("klassifikation") in BRUGT_KLASSER:
        return True
    # rengøring/ungeenhed/andet klassificeres som "ikke_traening" uanset status
    return r.get("klassifikation") == "ikke_traening" and r.get("status") not in IKKE_AFHOLDT_STATUS


def beregn(idag, nu_txt, acts, mapping, type_navn, non_training, sched_events, deltagelse_rows,
           vindue_fra, beslutninger, tilstand):
    """Returnér dict til styring-data.json["ubrugte_aktiviteter"].

    idag: date; nu_txt: 'YYYY-MM-DDTHH:MM[:SS]' (øjebliksbilledets tid, lokal);
    acts: /api/activity-listen; mapping: holdtyper.json["mapping"];
    sched_events: rå hold fra data/schedule_*.json; deltagelse_rows: deltagelse.json["hold"];
    vindue_fra: første dag i deltagelsens 6-måneders-vindue (ISO-dato);
    beslutninger: holdtype_beslutninger.json; tilstand: opmaerksomhed_tilstand.json.
    """
    graense = (idag - dt.timedelta(days=GRAENSE_DAGE)).isoformat()
    idag_txt = idag.isoformat()
    nu16 = nu_txt[:16]
    A = {a["entityId"]: a for a in acts}
    act_created = {aid: (a.get("createdTs") or "")[:19] for aid, a in A.items()}

    # Afholdte hold pr. aktivitet: nøgle eventId -> (dato, ugedag-tid)
    afholdt = {}
    navne_i_data = {}
    typer_i_data = {}
    for r in deltagelse_rows:
        aid = r["activityId"]
        navne_i_data.setdefault(aid, collections.Counter())[(r.get("holdnavn") or "").strip()] += 1
        typer_i_data.setdefault(aid, r.get("typeId"))
        if r["dato"] <= idag_txt and _brugt_raekke(r):
            afholdt.setdefault(aid, {})[r["eventId"]] = (r["dato"], f"{r['ugedag'].lower()} kl. {r['start']}")
    planlagt = {}
    for e in sched_events:
        aid, st = e["activityId"], e["startTime"][:16]
        navne_i_data.setdefault(aid, collections.Counter())[(e.get("name") or "").strip()] += 1
        if e.get("status") in IKKE_AFHOLDT_STATUS:
            continue
        if st[:10] >= idag_txt and st >= nu16:
            planlagt[aid] = min(planlagt.get(aid, st), st)
        elif st < nu16 and st[:10] >= vindue_fra:
            # fantom-hold (serien/aktiviteten oprettet efter holdets dato) tæller ikke
            if (e.get("createdTs") or "")[:16] > st or act_created.get(aid, "")[:16] > st:
                continue
            wd = UGEDAG[dt.date.fromisoformat(st[:10]).weekday()]
            afholdt.setdefault(aid, {}).setdefault(e["eventId"], (st[:10], f"{wd} kl. {st[11:16]}"))

    punkter_tilstand = (tilstand or {}).get("punkter", {})
    fejl = []
    gyldige = {}
    for aid, b in (beslutninger or {}).items():
        if aid.startswith("_"):
            continue
        if not isinstance(b, dict) or b.get("beslutning") not in BESLUTNINGER:
            fejl.append(f"holdtype_beslutninger.json: '{aid}' har ingen gyldig beslutning "
                        f"(skal være 'behold' eller 'fjernes') - ignoreret.")
            continue
        gyldige[aid] = b

    def tnavn(t):
        return type_navn.get(t, t or "ukendt")

    rows = []
    ubrugt_ids = set()
    for aid, a in A.items():
        typ = (mapping.get(aid) or {}).get("type", "ukendt")
        held = afholdt.get(aid, {})
        sidst = max(held.values()) if held else None
        sidst_dato, sidst_slot = (sidst if sidst else (None, None))
        oprettet = act_created.get(aid, "")[:10] or None
        ny = bool(oprettet and oprettet > graense)
        ubrugt = (not ny) and aid not in planlagt and (sidst_dato is None or sidst_dato < graense)
        if ubrugt:
            ubrugt_ids.add(aid)
        b = gyldige.get(aid)
        status = None
        if b and b["beslutning"] == "fjernes":
            status = "fjernes"
        elif ubrugt:
            status = "ubrugt"
            if b and b["beslutning"] == "behold":
                ref = b["sidst_afholdt"] if "sidst_afholdt" in b else b.get("dato")
                gentaget = sidst_dato is not None and (ref is None or sidst_dato > ref)
                if not gentaget:
                    status = "behold"
        if not status:
            continue
        noegle = ("fjernes:" if status == "fjernes" else "ubrugt:") + aid
        rows.append({
            "activityId": aid,
            "navn": a.get("name") or aid,
            "typeId": typ,
            "typeNavn": tnavn(typ),
            "traening": typ not in non_training and typ != "test",
            "status": status,
            "ubrugt": ubrugt,
            "sidstAfholdt": sidst_dato,
            "sidstHold": sidst_slot,
            "antalIVinduet": len(held),
            "planlagtNaeste": planlagt.get(aid),
            "oprettet": oprettet,
            "beslutning": b if (b and status in ("behold", "fjernes")) else None,
            "foersteGang": (punkter_tilstand.get(noegle) or {}).get("foerst") or idag_txt,
        })

    # Aktiviteter der kun findes i gamle data - ikke længere i /api/activity
    set_i_data = (set(navne_i_data) | set(gyldige)) - set(A)
    for aid in sorted(set_i_data):
        typ = (mapping.get(aid) or {}).get("type") or typer_i_data.get(aid) or "ukendt"
        held = afholdt.get(aid, {})
        b = gyldige.get(aid)
        rows.append({
            "activityId": aid,
            "navn": (navne_i_data.get(aid) or collections.Counter({"": 1})).most_common(1)[0][0] or aid,
            "typeId": typ,
            "typeNavn": tnavn(typ),
            "traening": typ not in non_training and typ != "test",
            "status": "findes_ikke",
            "ubrugt": True,
            "sidstAfholdt": max(held.values())[0] if held else None,
            "sidstHold": max(held.values())[1] if held else None,
            "antalIVinduet": len(held),
            "planlagtNaeste": None,
            "oprettet": None,
            "beslutning": b,
            "foersteGang": (punkter_tilstand.get("forsvundet:" + aid) or {}).get("foerst") or idag_txt,
        })

    # Hele holdtyper, hvor alle aktiviteter i /api/activity er ubrugte
    pr_type = {}
    for aid in A:
        pr_type.setdefault((mapping.get(aid) or {}).get("type", "ukendt"), []).append(aid)
    hele = sorted(t for t, ids in pr_type.items() if ids and all(i in ubrugt_ids for i in ids))
    for r in rows:
        r["heleTypen"] = r["typeId"] in hele and r["status"] != "findes_ikke"
        r["aktiviteterITypen"] = len(pr_type.get(r["typeId"], []))

    orden = {"ubrugt": 0, "fjernes": 1, "behold": 2, "findes_ikke": 3}
    rows.sort(key=lambda r: (orden[r["status"]], r["typeNavn"], r["sidstAfholdt"] or "", r["navn"]))
    return {
        "regel": (f"En goMember-aktivitet tælles som ubrugt, når intet hold er afholdt de seneste "
                  f"{GRAENSE_DAGE} dage (aflyste og udeladte hold tæller ikke), og intet ikke-aflyst hold "
                  f"er planlagt fra i dag og frem. Aktiviteter oprettet for under {GRAENSE_DAGE} dage "
                  "siden er ikke med."),
        "idag": idag_txt,
        "graense": graense,
        "vindueFra": vindue_fra,
        "heleTyper": [{"typeId": t, "typeNavn": tnavn(t), "aktiviteter": len(pr_type[t])} for t in hele],
        "aktiviteter": rows,
        "fejl": fejl,
    }


# ------------------------------------------------------------------ opmærksomhedspunkter
def _aktivitet_tekst(r):
    # Flere aktiviteter hedder bare "WOD" - sidste holds ugedag og tid skelner dem
    extra = (f", sidste hold {r['sidstHold']}" if r.get("sidstHold") else
             f", oprettet {dansk_dato(r['oprettet'])}" if r.get("oprettet") else "")
    return f"'{r['navn']}' (holdtype {r['typeNavn']}{extra})"


def _sidst_tekst(r, vindue_fra):
    if r.get("sidstAfholdt"):
        n = r["antalIVinduet"]
        return (f"sidst afholdt {dansk_dato(r['sidstAfholdt'])}; {n} hold afholdt i de sidste 6 måneder "
                f"(siden {dansk_dato(vindue_fra)})")
    return "ikke afholdt i de sidste 6 måneder (ingen data længere tilbage)"


def opmaerksomhedspunkter(ubrugte, ukendte):
    """Byg listen af punkter (noegle, slags, tekst) ud fra ubrugte_aktiviteter og ukendte aktiviteter.

    slags: "beslutning" (påmindes hver 30. dag, indtil det er løst) eller "info" (kun én gang).
    """
    pk = []
    for u in ukendte or []:
        navn = u.get("navn") or u["activityId"]
        pk.append({"noegle": "ukendt:" + u["activityId"], "slags": "beslutning", "emne": f"Uden holdtype: {navn}",
                   "tekst": f"Ny aktivitet uden holdtype: '{navn}'. Den vises som 'Ukendt (ny aktivitet)' på "
                            "styringssiden. Sig til Claude, hvilken holdtype den hører til."})
    vf = (ubrugte or {}).get("vindueFra")
    hele = {h["typeId"]: h for h in (ubrugte or {}).get("heleTyper", [])}
    for r in (ubrugte or {}).get("aktiviteter", []):
        emne = f"{r['typeNavn']}: {r['navn']}"
        mærke = "" if r["traening"] else " [ikke et træningshold]"
        if r["status"] == "ubrugt":
            hel = ""
            if r["typeId"] in hele:
                n = hele[r["typeId"]]["aktiviteter"]
                hel = (f" Hele holdtypen {r['typeNavn']} er ubrugt" +
                       (f" (alle {n} aktiviteter)." if n > 1 else "."))
            pk.append({"noegle": "ubrugt:" + r["activityId"], "slags": "beslutning", "emne": emne,
                       "tekst": f"Aktiviteten {_aktivitet_tekst(r)}{mærke} er ikke brugt i 2 måneder: "
                                f"{_sidst_tekst(r, vf)}, og intet hold er planlagt.{hel} "
                                "Skal den slettes, gøres inaktiv i goMember, eller beholdes?"})
        elif r["status"] == "fjernes":
            b = r.get("beslutning") or {}
            pk.append({"noegle": "fjernes:" + r["activityId"], "slags": "beslutning", "emne": emne,
                       "tekst": f"Du besluttede {dansk_dato(b.get('dato'))}, at aktiviteten {_aktivitet_tekst(r)}{mærke} skal "
                                "fjernes, men den findes stadig i goMember. Den skal slettes eller gøres inaktiv "
                                "i goMember i hånden."})
        elif r["status"] == "findes_ikke":
            b = r.get("beslutning")
            if b and b.get("beslutning") == "fjernes":
                tekst = (f"Aktiviteten {_aktivitet_tekst(r)} er nu væk fra goMember, som du besluttede. Der skal ikke "
                         "gøres mere (beslutningen kan slettes fra holdtype_beslutninger.json).")
            else:
                tekst = (f"Til orientering: aktiviteten {_aktivitet_tekst(r)}{mærke} står ikke længere i goMembers "
                         f"aktivitetsliste, men har hold i de gemte data: {_sidst_tekst(r, vf)}. "
                         "Der skal ikke tages stilling til noget.")
            pk.append({"noegle": "forsvundet:" + r["activityId"], "slags": "info", "emne": emne, "tekst": tekst})
    return pk


def planlaeg(punkter, tilstand, idag, paamind_dage=PAAMIND_DAGE):
    """Afgør hvilke punkter der skal skrives ud i dag, og returnér den nye tilstand.

    Returnerer (udskrift, ny_tilstand), hvor udskrift er en liste af (art, punkt) med
    art "ny" eller "påmindelse". Punkter der ikke længere findes, fjernes fra tilstanden
    (kommer de igen senere, er de "ny" igen). "info"-punkter skrives kun som "ny".
    """
    idag_txt = idag.isoformat()
    gamle = (tilstand or {}).get("punkter", {})
    nye = {}
    udskrift = []
    for p in punkter:
        k = p["noegle"]
        g = gamle.get(k)
        if not g:
            udskrift.append(("ny", p))
            nye[k] = {"foerst": idag_txt, "sidst": idag_txt, "emne": p.get("emne") or p["tekst"][:60]}
            continue
        rec = dict(g, emne=p.get("emne") or p["tekst"][:60])
        sidst = dt.date.fromisoformat(g.get("sidst") or g.get("foerst"))
        if p["slags"] != "info" and (idag - sidst).days >= paamind_dage:
            udskrift.append(("påmindelse", p))
            rec["sidst"] = idag_txt
        nye[k] = rec
    return udskrift, {"_forklaring": TILSTAND_FORKLARING, "punkter": dict(sorted(nye.items()))}


TILSTAND_FORKLARING = (
    "Skrives af opdater.py - ret ikke i hånden. Pr. opmærksomhedspunkt: hvornår det første gang blev "
    "nævnt (foerst) og sidst nævnt (sidst). Nye punkter nævnes én gang; uløste punkter højst hver "
    f"{PAAMIND_DAGE}. dag. Et punkt, der er løst, fjernes herfra.")


def formater(udskrift):
    """Linjerne til opdater.py's opsummering (tom liste, hvis intet skal nævnes)."""
    if not udskrift:
        return []
    ud = ["", "Opmærksomhedspunkter:"]
    for art, p in udskrift:
        ud.append(f"OPMÆRKSOMHED ({art}): {p['tekst']}")
    return ud


# ------------------------------------------------------------------ indlæsning fra filer
def fra_filer(kortlaeg_dir, idag, nu_txt, non_training):
    """Beregn listen ud fra filerne i kortlaeg_dir (data/, holdtyper.json, deltagelse.json, ...)."""
    data = os.path.join(kortlaeg_dir, "data")
    acts = _load(os.path.join(data, "activity.json"), [])
    ht = _load(os.path.join(kortlaeg_dir, "holdtyper.json"), {})
    events = []
    for fn in sorted(glob.glob(os.path.join(data, "schedule_*.json"))):
        for day in _load(fn, []):
            events.extend(day.get("slots") or [])
    d = _load(os.path.join(kortlaeg_dir, "deltagelse.json"), {}) or {}
    rows = d.get("hold", [])
    vf = ((d.get("_meta") or {}).get("vindue") or [None])[0] or min((r["dato"] for r in rows), default=idag.isoformat())
    return beregn(idag, nu_txt, acts, ht.get("mapping", {}), {t["id"]: t["navn"] for t in ht.get("holdtyper", [])},
                  non_training, events, rows, vf,
                  _load(os.path.join(kortlaeg_dir, BESLUTNINGER_FIL), {}),
                  _load(os.path.join(kortlaeg_dir, TILSTAND_FIL), {}))


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Vis goMember-aktiviteter, der ikke er brugt i 2 måneder (offline).")
    ap.add_argument("--dato", help="regn denne dato (YYYY-MM-DD) som 'i dag'")
    a = ap.parse_args(argv)
    here = os.path.dirname(os.path.abspath(__file__))
    idag = dt.date.fromisoformat(a.dato) if a.dato else dt.date.today()
    res = fra_filer(here, idag, idag.isoformat() + "T00:00", {"rengoering", "ungeenhed"})
    pk = opmaerksomhedspunkter(res, [])
    for p in pk:
        print(f"[{p['slags']}] {p['tekst']}")
    for f in res["fejl"]:
        print("FEJL:", f)
    if not pk:
        print("Alle hold er i brug.")


if __name__ == "__main__":
    sys.exit(main())
