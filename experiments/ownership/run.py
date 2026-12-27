"""Query effective dates and recording cutoffs in a disposable HydraDB graph."""
import csv
from pathlib import Path

from neo4j import GraphDatabase

from .server import local_node

HERE = Path(__file__).resolve().parent
CONNECT = """
UNWIND $rows AS row
MATCH (v:Ownership {id: row.s}), (t:Team {id: row.d})
CREATE (v)-[:FOR_TEAM {id: row.rid, note: row.note}]->(t)
"""
READ_EDGES = """
MATCH (v:Ownership)-[e:FOR_TEAM]->(t:Team)
RETURN v.id AS src, t.id AS dst, e.note AS note
"""


def load_events(session):
    if session.run("MATCH (n) RETURN n LIMIT 1").peek() is not None:
        raise RuntimeError("Refusing to populate a non-empty database.")
    with (HERE / "changes.csv").open(encoding="utf-8", newline="") as src:
        rows = list(csv.DictReader(src))
    for team in sorted({int(row["team"]) for row in rows}):
        session.run("CREATE (:Team {id: $team})", team=team).consume()
    links = []
    for row in rows:
        event = int(row["event"])
        session.run("CREATE (:Ownership {id: $id, owner: $name, effective: $start, recorded: $seen})",
                    id=event, name=row["owner"], start=int(row["effective"]),
                    seen=int(row["recorded"])).consume()
        links.append(dict(s=event, d=int(row["team"]), rid=event + 1000, note=f"event-{event}"))
    session.run(CONNECT, rows=links).consume()
    edges = [tuple(r.values()) for r in session.run(READ_EDGES)]
    if sorted(edges) != sorted((r["s"], r["d"], r["note"]) for r in links):
        raise ValueError("Edge endpoints or notes differ from input.")
    print(f"relationships={len(edges)} | endpoints and notes verified")


def check_cases(session):
    query = (HERE / "lookup.cypher").read_text(encoding="utf-8")

    def owner(team, day, cutoff, lookup=query):
        result = session.run(lookup, team=team, day=day, cutoff=cutoff)
        row = result.single()
        return row["owner"] if row is not None else None

    for day, cutoff, expected in [(20260111, 20260112, "B"), (20260111, 20260111, "A"),
                                  (20260109, 20260112, "A"), (20260110, 20260112, "B")]:
        actual = owner(38100, day, cutoff)
        if actual != expected:
            raise ValueError(f"Expected {expected} for {day} at {cutoff}, got {actual}")
        print(f"effective={day} | as_of={cutoff} | owner={actual}")

    # On team 38200 only, both days match. IDs encode entry order by construction.
    tie = owner(38200, 20260111, 20260112)
    reverse = owner(38200, 20260111, 20260112, query.replace("r.id DESC", "r.id ASC"))
    if (tie, reverse) != ("Y", "X"):
        raise ValueError("The ID tie-break control changed.")
    print(f"tie | highest ID={tie} | reversed order={reverse}")

    if owner(38200, 20260109, 20260112) is not None:
        raise ValueError("A future event leaked into an earlier day.")
    print("before first assignment | no eligible event")

    # These are expected failures of the business rule, not correct assignments.
    for team, case, required in [(38300, "postponement", "A"), (38400, "backdated replacement", "C")]:
        observed = owner(team, 20260111, 20260112)
        print(f"{case} | observed={observed} | required={required} | unsupported")
        if observed != "B":
            raise ValueError(f"The documented limitation changed for {team}. Re-evaluate the example.")


def main():
    with local_node() as (uri, auth), GraphDatabase.driver(uri, auth=auth) as driver:
        with driver.session(database="default") as session:
            load_events(session)
            check_cases(session)


if __name__ == "__main__":
    main()
