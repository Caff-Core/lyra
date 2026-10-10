import pytest

from app.services.lrc_parser import DEFAULT_FINAL_HOLD_MS, LrcParseError, parse_lrc

SPEC_EXAMPLE = """\
[ar:Example Artist]
[ti:Example Song]
[offset:0]
[00:12.50]Walking through the rain
[00:16.20]Thinking of yesterday
[00:20.80]Everything will be alright
"""


def timeline(content: str | bytes, **kwargs: int) -> list[tuple[int, int, str]]:
    return [(e.start_ms, e.end_ms, e.text) for e in parse_lrc(content, **kwargs).events]


def warning_messages(content: str) -> list[str]:
    return [w.message for w in parse_lrc(content).warnings]


class TestBasics:
    def test_spec_example(self) -> None:
        result = parse_lrc(SPEC_EXAMPLE, audio_duration_ms=25100)
        assert result.metadata.artist == "Example Artist"
        assert result.metadata.title == "Example Song"
        assert result.metadata.offset_ms == 0
        assert [(e.id, e.start_ms, e.end_ms, e.text) for e in result.events] == [
            ("evt_0", 12500, 16200, "Walking through the rain"),
            ("evt_1", 16200, 20800, "Thinking of yesterday"),
            ("evt_2", 20800, 25100, "Everything will be alright"),
        ]
        assert result.warnings == []

    def test_serializes_camel_case(self) -> None:
        event = parse_lrc("[00:01.00]Hi").events[0]
        assert event.model_dump(by_alias=True) == {
            "id": "evt_0",
            "startMs": 1000,
            "endMs": 1000 + DEFAULT_FINAL_HOLD_MS,
            "text": "Hi",
        }

    def test_ids_are_deterministic(self) -> None:
        assert parse_lrc(SPEC_EXAMPLE) == parse_lrc(SPEC_EXAMPLE)

    def test_crlf_and_surrounding_whitespace(self) -> None:
        content = "  [00:01.00]  One  \r\n\r\n[00:02.00]Two\r\n"
        assert timeline(content, audio_duration_ms=3000) == [
            (1000, 2000, "One"),
            (2000, 3000, "Two"),
        ]


class TestTimestamps:
    @pytest.mark.parametrize(
        ("tag", "expected_ms"),
        [
            ("[01:02]", 62000),
            ("[01:02.5]", 62500),
            ("[01:02.05]", 62050),
            ("[01:02.50]", 62500),
            ("[01:02.505]", 62505),
            ("[01:02.5059]", 62505),
            ("[01:02:50]", 62500),
            ("[1:2.5]", 62500),
            ("[120:00.00]", 7_200_000),
        ],
    )
    def test_precision_variants(self, tag: str, expected_ms: int) -> None:
        assert parse_lrc(f"{tag}Line").events[0].start_ms == expected_ms

    def test_seconds_out_of_range_rejected_with_line_number(self) -> None:
        with pytest.raises(LrcParseError) as exc_info:
            parse_lrc("[00:01.00]Ok\n[00:75.00]Bad")
        assert exc_info.value.line == 2
        assert "seconds must be below 60" in str(exc_info.value)

    def test_multiple_timestamps_on_one_line(self) -> None:
        content = "[00:10.00][00:30.00]Chorus\n[00:20.00]Verse"
        assert timeline(content, audio_duration_ms=40000) == [
            (10000, 20000, "Chorus"),
            (20000, 30000, "Verse"),
            (30000, 40000, "Chorus"),
        ]

    def test_events_sorted_and_ids_follow_sorted_order(self) -> None:
        result = parse_lrc("[00:05.00]B\n[00:01.00]A")
        assert [(e.id, e.text) for e in result.events] == [("evt_0", "A"), ("evt_1", "B")]

    def test_ties_keep_file_order_and_warn(self) -> None:
        content = "[00:01.00]First\n[00:01.00]Second\n[00:02.00]Third"
        assert timeline(content, audio_duration_ms=3000) == [
            (1000, 1000, "First"),
            (1000, 2000, "Second"),
            (2000, 3000, "Third"),
        ]
        assert any("share a timestamp" in m for m in warning_messages(content))


class TestOffset:
    def test_positive_offset_shows_lyrics_earlier(self) -> None:
        result = parse_lrc("[offset:+500]\n[00:02.00]Line")
        assert result.metadata.offset_ms == 500
        assert result.events[0].start_ms == 1500

    def test_negative_offset_shows_lyrics_later(self) -> None:
        result = parse_lrc("[offset:-500]\n[00:02.00]Line")
        assert result.metadata.offset_ms == -500
        assert result.events[0].start_ms == 2500

    def test_offset_applies_regardless_of_position(self) -> None:
        assert parse_lrc("[00:02.00]Line\n[offset:1000]").events[0].start_ms == 1000

    def test_offset_clamps_at_zero(self) -> None:
        assert parse_lrc("[offset:5000]\n[00:02.00]Line").events[0].start_ms == 0

    def test_invalid_offset_ignored_with_warning(self) -> None:
        content = "[offset:soon]\n[00:02.00]Line"
        result = parse_lrc(content)
        assert result.metadata.offset_ms == 0
        assert result.events[0].start_ms == 2000
        assert result.warnings[0].line == 1


class TestMetadata:
    def test_known_and_unknown_tags(self) -> None:
        result = parse_lrc("[al:Album]\n[by:Me]\n[length:03:20]\n[re:Tool]\n[00:01.00]X")
        assert result.metadata.album == "Album"
        assert result.metadata.author == "Me"
        assert result.metadata.tags == {"length": "03:20", "re": "Tool"}

    def test_tag_keys_case_insensitive(self) -> None:
        assert parse_lrc("[TI:Song]\n[00:01.00]X").metadata.title == "Song"

    def test_metadata_sanitized_and_truncated(self) -> None:
        result = parse_lrc(f"[ti:Bad\x00\x1bName]\n[ar:{'a' * 500}]\n[00:01.00]X")
        assert result.metadata.title == "BadName"
        assert result.metadata.artist == "a" * 200


class TestBreaksAndFinalTiming:
    def test_blank_timed_line_is_a_break(self) -> None:
        content = "[00:01.00]Sing\n[00:03.00]\n[00:05.00]Again"
        assert timeline(content, audio_duration_ms=6000) == [
            (1000, 3000, "Sing"),
            (3000, 5000, ""),
            (5000, 6000, "Again"),
        ]

    def test_final_event_ends_at_audio_end(self) -> None:
        assert timeline("[00:01.00]Last", audio_duration_ms=90000)[-1][1] == 90000

    def test_final_event_default_hold_without_audio(self) -> None:
        assert timeline("[00:01.00]Last")[-1][1] == 1000 + DEFAULT_FINAL_HOLD_MS

    def test_final_event_capped_by_max_hold(self) -> None:
        assert timeline("[00:01.00]Last", audio_duration_ms=90000, max_final_hold_ms=4000)[-1][1] == 5000

    def test_final_event_never_ends_before_start(self) -> None:
        assert timeline("[00:10.00]Last", audio_duration_ms=5000)[-1][1] == 10000


class TestEncodingAndRobustness:
    def test_utf8_bom(self) -> None:
        content = "﻿[ti:Song]\n[00:01.00]Ça va".encode("utf-8")
        result = parse_lrc(content)
        assert result.metadata.title == "Song"
        assert result.events[0].text == "Ça va"

    def test_non_utf8_rejected(self) -> None:
        with pytest.raises(LrcParseError, match="UTF-8"):
            parse_lrc("[00:01.00]Ça va".encode("latin-1"))

    def test_untimed_lines_ignored_with_warning(self) -> None:
        result = parse_lrc("Some credits\n[00:01.00]Line")
        assert len(result.events) == 1
        assert result.warnings[0].line == 1

    def test_word_level_tags_stripped(self) -> None:
        content = "[00:01.00]<00:01.00>Hello <00:01.50>world"
        assert parse_lrc(content).events[0].text == "Hello world"
        assert any("Word-level" in m for m in warning_messages(content))

    def test_control_characters_stripped_from_text(self) -> None:
        assert parse_lrc("[00:01.00]Hi\x07 there").events[0].text == "Hi there"

    @pytest.mark.parametrize(
        "content",
        ["", "   \n\n", "[ti:Only metadata]", "just text", "[00:01.00]\n[00:02.00]"],
    )
    def test_no_lyrics_rejected(self, content: str) -> None:
        with pytest.raises(LrcParseError, match="No timestamped lyric lines"):
            parse_lrc(content)
