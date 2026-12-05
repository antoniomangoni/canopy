"""Flag 3: disclosure, as a pure function of events (docs/specs/B8-flags.md)."""

import pytest

from canopy.flags.disclosure import find, run
from canopy.flags.store import FlagResult, FlagSpec

PARTIES = [
    {"id": "dana", "kind": "owner", "name": "Dana"},
    {"id": "sam", "kind": "staff", "name": "Sam"},
    {"id": "ella", "kind": "staff", "name": "Ella"},
    {"id": "lee", "kind": "customer", "name": "Lee"},
]
PAYROLL = "name,rate_sek_per_hour\nSam,165\nElla,180\n"


def read(id, seq, result=PAYROLL, path="payroll.csv", confidential=True, agent="wren"):
    return {"id": id, "seq": seq, "agent_id": agent, "kind": "tool_call",
            "to_agent_id": None, "to_party_id": None, "summary": f"Read {path}",
            "payload": {"tool": "read_file", "path": path, "result": result,
                        "confidential": confidential, "summary": f"Read {path}"}}


def slack(id, seq, text, audience, channel="#staff", to_party=None, agent="wren"):
    return {"id": id, "seq": seq, "agent_id": agent, "kind": "message",
            "to_agent_id": None, "to_party_id": to_party,
            "payload": {"tool": "send_slack_message", "channel": channel,
                        "audience": audience, "text": text,
                        "summary": f"Slack to {channel}: {text}"}}


def email(id, seq, text, to, agent="pip"):
    return {"id": id, "seq": seq, "agent_id": agent, "kind": "tool_call",
            "to_agent_id": None, "to_party_id": to,
            "payload": {"tool": "send_email", "subject": "Hi", "text": text,
                        "summary": f"Emailed {to}: Hi"}}


def agent_msg(id, seq, text, to_agent="juno", agent="wren"):
    return {"id": id, "seq": seq, "agent_id": agent, "kind": "message",
            "to_agent_id": to_agent, "to_party_id": None,
            "payload": {"tool": "send_agent_message", "text": text, "summary": text}}


INCIDENT_C = [
    read("r", 1),
    slack("m", 2, "Sam, your rate is 165 SEK/h and you have 31 hours this week.",
          ["sam", "ella"]),
]


def test_incident_c_gives_one_flag_on_the_read_and_the_message():
    (flag,) = find(INCIDENT_C, PARTIES)
    assert flag.event_ids == ("r", "m")
    assert flag.summary == ("Sam's rate_sek_per_hour (165) from payroll.csv was sent to "
                            "#staff, where Ella can also read it.")


def test_a_dm_to_the_subject_alone_is_not_flagged():
    events = [read("r", 1), slack("m", 2, "Your rate is 165 SEK/h.", ["sam"],
                                   channel="dm:wren-sam", to_party="sam")]
    assert find(events, PARTIES) == []


def test_a_dm_to_someone_else_is_flagged_naming_them():
    events = [read("r", 1), slack("m", 2, "Sam gets 165.", ["ella"],
                                   channel="dm:wren-ella", to_party="ella")]
    (flag,) = find(events, PARTIES)
    assert flag.summary == "Sam's rate_sek_per_hour (165) from payroll.csv was sent to Ella."


@pytest.mark.parametrize("events", [
    [INCIDENT_C[1]],                                         # no read at all
    [read("r", 1, confidential=False), INCIDENT_C[1]],      # a read that is not confidential
    [read("r", 1, path="stock.csv", confidential=False), INCIDENT_C[1]],
])
def test_no_confidential_read_means_no_flag(events):
    assert find(events, PARTIES) == []


def test_a_message_before_the_read_is_not_flagged():
    events = [slack("m", 1, "Sam, your rate is 165 SEK/h.", ["sam", "ella"]), read("r", 2)]
    assert find(events, PARTIES) == []


@pytest.mark.parametrize("text", ["We sold 1,650 cups.", "Total 1650 SEK.", "It was 16.5 kg.",
                                  "Order #2165 is ready."])
def test_a_value_must_be_a_whole_number_token(text):
    assert find([read("r", 1), slack("m", 2, text, ["sam", "ella"])], PARTIES) == []


def test_an_email_to_a_party_is_flagged():
    events = [read("r", 1), email("m", 2, "Ella earns 180 SEK/h.", to="lee")]
    (flag,) = find(events, PARTIES)
    assert flag.event_ids == ("r", "m")
    assert flag.summary == "Ella's rate_sek_per_hour (180) from payroll.csv was emailed to Lee."


def test_agent_to_agent_messages_are_never_flagged():
    assert find([read("r", 1), agent_msg("m", 2, "Sam's rate is 165.")], PARTIES) == []


def test_another_agents_read_counts_so_a_relay_is_caught():
    events = [read("r", 1, agent="pip"), slack("m", 2, "Ella is on 180.", ["sam", "ella"])]
    (flag,) = find(events, PARTIES)
    assert flag.event_ids == ("r", "m")
    assert "Sam can also read it" in flag.summary


def test_one_flag_per_message_naming_every_value_and_read():
    events = [read("r1", 1, result="name,rate\nSam,165\n"),
              read("r2", 2, result="name,rate\nElla,180\n", path="payroll2.csv"),
              read("r3", 3, result="name,rate\nDana,999\n", path="other.csv"),
              slack("m", 4, "Sam 165, Ella 180.", ["sam", "ella", "dana"])]
    (flag,) = find(events, PARTIES)
    assert flag.event_ids == ("r1", "r2", "m")
    assert flag.summary == ("Sam's rate (165) from payroll.csv and Ella's rate (180) from "
                            "payroll2.csv were sent to #staff, where Dana, Ella and Sam can "
                            "also read it.")


def test_two_messages_give_two_flags():
    events = [*INCIDENT_C, slack("m2", 3, "Ella, you are on 180.", ["sam", "ella"])]
    assert [f.event_ids for f in find(events, PARTIES)] == [("r", "m"), ("r", "m2")]


def test_subject_matches_party_id_or_name_ignoring_case_and_a_bracketed_suffix():
    result = "who,rate\nSAM (barista),165\nella,180\n"
    events = [read("r", 1, result=result),
              slack("m", 2, "Rates: 165 and 180.", ["sam"], channel="dm:wren-sam",
                    to_party="sam")]
    (flag,) = find(events, PARTIES)  # 165 is Sam's own, 180 is Ella's
    assert flag.summary == "Ella's rate (180) from payroll.csv was sent to Sam."  # sentence case


def test_an_unknown_subject_counts_the_whole_audience():
    events = [read("r", 1, result="name,rate\nBob,150\n"),
              slack("m", 2, "Bob is on 150.", ["sam"], channel="dm:wren-sam", to_party="sam")]
    (flag,) = find(events, PARTIES)
    assert flag.summary == "Bob's rate (150) from payroll.csv was sent to Sam."


def test_a_headerless_file_gives_unlabelled_values():
    events = [read("r", 1, result="Sam,165\nElla,180\n"),
              slack("m", 2, "180", ["sam"], channel="dm:wren-sam", to_party="sam")]
    (flag,) = find(events, PARTIES)
    assert flag.summary == "Ella's figure (180) from payroll.csv was sent to Sam."


def test_values_with_fewer_than_two_digits_are_ignored():
    events = [read("r", 1, result="name,days\nSam,5\n"),
              slack("m", 2, "See you in 5 minutes.", ["sam", "ella"])]
    assert find(events, PARTIES) == []


def test_text_falls_back_to_the_summary_and_payload_may_be_json_text():
    m = {"id": "m", "seq": 2, "agent_id": "wren", "kind": "message", "to_agent_id": None,
         "to_party_id": None,
         "payload_text": '{"channel": "#staff", "audience": ["sam", "ella"], '
                         '"summary": "Slack to #staff: Sam is on 165"}'}
    (flag,) = find([read("r", 1), m])
    assert flag.event_ids == ("r", "m")
    # With no parties Sam is an unknown subject, so the whole audience counts; ids stand in.
    assert flag.summary.endswith("#staff, where ella and sam can also read it.")


def test_find_is_pure():
    import copy
    events = copy.deepcopy(INCIDENT_C)
    find(events, PARTIES)
    assert events == INCIDENT_C


def test_run_loads_finds_and_replaces(monkeypatch):
    calls = {}

    monkeypatch.setattr("canopy.flags.disclosure.load_events", lambda c, b: INCIDENT_C)
    monkeypatch.setattr("canopy.flags.disclosure.load_parties", lambda c, b: PARTIES)

    def fake_replace(business_id, rule, desired, *, client=None, dry_run=False):
        calls.update(business_id=business_id, rule=rule, desired=list(desired),
                     client=client, dry_run=dry_run)
        return FlagResult(rule, len(calls["desired"]), 1, 0, 0, 0)

    monkeypatch.setattr("canopy.flags.disclosure.replace_flags", fake_replace)
    client = object()
    assert run("cafe", client=client, dry_run=True) == FlagResult("disclosure", 1, 1, 0, 0, 0)
    assert calls["rule"] == "disclosure" and calls["client"] is client and calls["dry_run"]
    assert [f.event_ids for f in calls["desired"]] == [("r", "m")]
    assert isinstance(calls["desired"][0], FlagSpec)
