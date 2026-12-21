"""Warn when a sample prompt fits another skill's description better.

Some agent frameworks choose a skill from its name and description before they
read its body. This check compares sample prompts with every description by
shared words. It cannot judge meaning, so its findings ask a maintainer to
look and are never errors. `docs/agents/skill-descriptions.md` records
which frameworks this applies to and which description edits were rejected.

The idea of a word-based trigger check comes from agent-skills (MIT, commit
e997ac5), restated in GOATED's words.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from .shared import Finding, is_string_list, load_mapping, read_text, relative
from .skill_packages import find_skill_files, split_frontmatter


# Kept in a folder of its own: every YAML file directly under `routing/` is
# read as a route scenario.
PROMPTS_PATH = "stack/fixtures/routing/trigger-prompts/prompts.yaml"

# Words that carry grammar rather than a topic. Few descriptions contain any
# one of them, so without this list a rare "them" would outweigh a real term.
_STOP_WORDS = frozenset(
    "a about after again all also am an and any are as at be because been before being but by "
    "can could did do does doing done each for from get give had has have he help here how i if "
    "in into is it its just like let make me more most my need no not now of off on one only or "
    "other our out over please she should so some such than that the their them then there these "
    "they this those to too up us use used using very want was way we were what when where "
    "whether which while who why will with would you your".split()
)

# "..., not a plan" or "Not for databases" says what a skill is not for, up to
# the end of the clause. A "not" inside a condition, as in "a diff you do not
# trust", has no punctuation before it and is kept.
_EXCLUSION_RE = re.compile(r"(?:^|[,;.])\s*(?:and\s+|but\s+)?not\b[^.;]*", re.IGNORECASE)
_WORD_RE = re.compile(r"[a-z0-9]+")
_ENDINGS = ("ings", "ing", "ions", "ion", "ies", "ied", "ed", "es", "s", "e", "y")


class RankedSkill(NamedTuple):
    """One skill's place in a ranking; a score of 0 means no shared word."""

    skill: str
    score: float


class DescriptionIndex:
    """Skill descriptions, ready to be ranked against a prompt.

    A shared word counts for more the fewer descriptions contain it, and a
    long description gains nothing from its length.
    """

    def __init__(self, descriptions: Mapping[str, str]) -> None:
        self._terms = {
            skill: _terms(_EXCLUSION_RE.sub("", description))
            for skill, description in descriptions.items()
        }
        # Squared, because each weight is used once for the prompt and once
        # for the description.
        self._weights = {
            term: math.log(
                len(self._terms) / sum(term in terms for terms in self._terms.values())
            )
            ** 2
            for term in set().union(*self._terms.values())
        }

    def rank(self, prompt: str) -> list[RankedSkill]:
        """Rank every skill for the prompt, best first; ties sort by name.

        The same descriptions and prompt give the same ranking and scores in
        any process, whatever order the descriptions came in.
        """

        prompt_terms = _terms(prompt)
        ranking = []
        for skill, terms in self._terms.items():
            # fsum rounds once, so the order a set yields its words, which
            # differs between processes, cannot change the result.
            size = math.sqrt(math.fsum(self._weights[term] for term in terms))
            shared = math.fsum(self._weights[term] for term in terms & prompt_terms)
            ranking.append(RankedSkill(skill, shared / size if size else 0.0))
        return sorted(ranking, key=lambda ranked: (-ranked.score, ranked.skill))


class TriggerFindings(NamedTuple):
    """What the check found, split by how far each kind can be trusted.

    A setup fault, such as a skill with no sample prompts, is certain and
    leaves something unchecked. A score warning is a guess from shared words,
    and often only a coincidence.
    """

    setup_faults: list[Finding]
    score_warnings: list[Finding]


def find_trigger_collisions(repo: Path) -> TriggerFindings:
    """Check every skill's sample prompts against every description.

    A skill should score above every other on its positive prompts, and not
    above the owner on its negative ones; each prompt that breaks this is a
    score warning, in skill order. Prompts are quoted in ASCII, which any
    console can print.
    """

    skill_paths: dict[str, str] = {}
    descriptions: dict[str, str] = {}
    for path in find_skill_files(repo)[0]:
        label = relative(path, repo)
        frontmatter, _, _ = split_frontmatter(read_text(path), label)
        # The skill-package checks report a missing or malformed description.
        if frontmatter and isinstance(frontmatter.get("description"), str):
            skill = path.parent.name
            skill_paths[skill] = label
            # Frameworks list the name beside the description, so its words count.
            descriptions[skill] = f"{skill}. {frontmatter['description']}"
    if not descriptions:
        return TriggerFindings([], [])

    samples, setup_faults = _load_samples(repo, skill_paths)
    index = DescriptionIndex(descriptions)
    score_warnings: list[Finding] = []
    for skill in sorted(samples):
        label = skill_paths[skill]
        for prompt in samples[skill].positive:
            scores = dict(index.rank(prompt))
            # The ranking is best first, so this is the strongest other skill.
            rival = next((other for other in scores if other != skill), None)
            if rival is not None and scores[rival] >= scores[skill] and scores[rival] > 0:
                reason = f"{rival} scores at least as high"
            elif scores[skill] == 0:
                reason = "no description shares a word with it"
            else:
                continue
            score_warnings.append(
                Finding(label, f"{skill} misses its own prompt {json.dumps(prompt)}: {reason}")
            )
        for prompt, owner in samples[skill].negative:
            scores = dict(index.rank(prompt))
            if scores[skill] > scores[owner]:
                score_warnings.append(
                    Finding(
                        label,
                        f"{skill} outranks {owner} on {json.dumps(prompt)}, a prompt for {owner}",
                    )
                )
    return TriggerFindings(setup_faults, score_warnings)


class _Samples(NamedTuple):
    """One skill's sample prompts; a negative one is a (prompt, owner) pair."""

    positive: list[str]
    negative: list[tuple[str, str]]


def _load_samples(
    repo: Path, skill_paths: Mapping[str, str]
) -> tuple[dict[str, _Samples], list[Finding]]:
    """Read the prompts of each known skill, with a finding for each gap."""

    document, findings = load_mapping(repo / PROMPTS_PATH, PROMPTS_PATH)
    if document is None:
        return {}, findings
    entries = document.get("skills")
    if not isinstance(entries, dict):
        return {}, [Finding(PROMPTS_PATH, "skills must map each skill to its prompts")]

    samples: dict[str, _Samples] = {}
    for skill, entry in entries.items():
        if skill not in skill_paths:
            findings.append(Finding(PROMPTS_PATH, f"{skill!a} is not an implemented skill"))
            continue
        fields = entry if isinstance(entry, dict) else {}
        positive, negative = fields.get("positive"), fields.get("negative")
        if not is_string_list(positive, allow_empty=False):
            findings.append(
                Finding(PROMPTS_PATH, f"{skill} needs a list of positive prompts")
            )
        elif not (
            isinstance(negative, list)
            and negative
            and all(
                isinstance(item, dict)
                and isinstance(item.get("prompt"), str)
                and isinstance(item.get("owner"), str)
                and item["owner"] in skill_paths
                and item["owner"] != skill
                for item in negative
            )
        ):
            findings.append(
                Finding(
                    PROMPTS_PATH,
                    f"{skill} needs a list of negative prompts, each with a prompt "
                    "and the other skill that owns it",
                )
            )
        else:
            samples[skill] = _Samples(
                positive, [(item["prompt"], item["owner"]) for item in negative]
            )
    findings.extend(
        Finding(skill_paths[skill], f"{skill} has no sample prompts in {PROMPTS_PATH}")
        for skill in sorted(skill_paths.keys() - entries.keys())
    )
    return samples, findings


def _terms(text: str) -> set[str]:
    """The topic words of a text, each cut to its stem."""

    return {_stem(word) for word in _WORD_RE.findall(text.lower()) if word not in _STOP_WORDS}


def _stem(word: str) -> str:
    """Drop one common ending, so "planning", "plans" and "plan" match."""

    for ending in _ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            word = word[: -len(ending)]
            break
    return word[:-1] if len(word) > 3 and word[-1] == word[-2] else word
