"""Reads the pushes a person asks for in a typed prompt, in ordinary words
(Ticket 169).

A request lifts a hard limit, so each "push" counts only when all of these
hold, and wording the rules cannot place is no request:

- the person wrote it as their own words, not as text they show (`_typed`);
- the words before it ask for it (`_is_asked`);
- the words after it end the request or go on to something else, and do not
  narrow it, put it off, or ask about it (`_stands`);
- nothing later in the prompt takes it back (`WITHDRAWS_RE`).

It knows no checkout, so it cannot tell a remote's name from a branch's: it
returns the words, and `pushes.check` settles what they name. The enforcement
contract's Overrides section states the reading; change both together.
"""

from __future__ import annotations

import re
from bisect import bisect_right

ANY_CASE = re.IGNORECASE
S = r"[ \t]+"  # The space between two words, on one line.
# A sentence whose text on one side of the push is longer than this is not
# read: nobody asks for a push that way, and it bounds the matching below.
MAX_SENTENCE = 1500

# Text the person shows: fenced code (an unclosed fence runs to the end),
# blockquote lines, indented code, and quoted spans that hold "push" (a
# quoted branch name alone stays). A curly quote left open runs to the end of
# its line, which also keeps many open ones from being read over and over.
SHOWN_RES = (
    re.compile(r"(```|~~~).*?(?:\1|\Z)", re.DOTALL),
    re.compile(r"^[ \t]*>.*$", re.MULTILINE),
    re.compile(r"^(?: {4}|\t)(?![ \t]*(?:[-*+•]|\d+[.)])[ \t]).*$", re.MULTILINE),
)
QUOTED_SPAN_RE = re.compile(
    r"\"[^\"\n]*\"|“[^”\n]*”?|`[^`\n]*`|‘(?:[^’\n]|’(?=\w))*’?|(?<!\w)'[^'\n]*'(?!\w)")
# "don`t" and "don´t", typed for "don't".
MISTYPED_APOSTROPHE_RE = re.compile(r"(?<=n)[`´](?=t\b)", ANY_CASE)
# A line that breaks after one of these goes on in the next: "Do not\npush".
WRAPPED_RE = re.compile(
    r"\b(not|don[’']?t|never|to|before|after|if|when|until|unless|should|we|you|I|the|a|or|and)"
    r"[ \t]*\n[ \t]*", ANY_CASE)
SENTENCE_END_RE = re.compile(r"[.!?]+(?=[)\]\"'’”]*(?:\s|$))|\n")
CLAUSE_BREAK_RE = re.compile(r"[,;:](?=\s)|\(|[ \t][-–]{1,2}(?=[ \t])|—")
LIST_MARK_RE = re.compile(r"^([ \t]*)(?:[*+•]|\d+[.)])(?=[ \t])", re.MULTILINE)
COLON_RE = re.compile(r".*:(?=\s)", re.DOTALL)
LIST_ITEM_RE = re.compile(r"[ \t]*-[ \t]")

VERB_RE = re.compile(r"(?<![\w/.-])(?P<force>force[- ]?)?push(?![\w-])", ANY_CASE)

# --- What a push names -----------------------------------------------------

# Words that may follow a complete request, and so are never read as a name.
CLOSERS = (r"now|please|up|too|again|first|directly|immediately|asap|today|right now|right away|"
           r"straight away|for me|as well|already|pls|plz|thanks|thank you|thx|ty|cheers|lol")
CONNECTIVES = (r"and|then|so|with|without|for|as(?![ \t]+an?\b)|because|since|before|after|once|when|"
               r"whenever|if|unless|until|but|while|using|via")
NAME = (rf"(?:(?!(?:{CLOSERS}|{CONNECTIVES}|to|or)\b)|(?=[`\"']))"
        r"[`\"']?(?P<%s>[A-Za-z0-9](?:[\w./-]*\w)?)[`\"']?(?=[\s.,;:!?()]|$)")
DETERMINERS = rf"(?:(?:the|our|my|your|local|remote|merged|updated|latest){S})*"
# What is pushed. `thing` is work with no branch named; `branch` names one;
# `other` is anything else ("develop", "the tags"), read only before a "to"
# and kept as a name, so that it clears no branch but one called that.
OTHER_WORD = rf"(?!(?:{CONNECTIVES}|to|or|not)\b)[\w'’`\"./-]+"
OBJECT = (
    rf"(?:{S}(?:"
    rf"(?P<thing>(?:it|this|that|them|these|those|everything)(?:{S}all)?|all|"
    rf"what(?:ever)?{S}(?:we|you|I)(?:[’']ve|{S}have)(?:{S}(?:got|done|so{S}far))*|"
    rf"(?:all{S}(?:of{S})?)?(?:(?:the|my|your|our|these|those|this|that){S})?"
    rf"(?:(?:last|latest|new|recent|local|merged|"
    rf"committed|remaining){S})?"
    r"(?:commits?|merges?|changes|work|code|fix(?:es)?|updates?)|"
    rf"(?:this|(?:the|my|your|our){S}(?:current|checked[- ]out)){S}branch)(?![\w-])|"
    rf"{DETERMINERS}{NAME % 'named'}{S}branch\b|"
    rf"{DETERMINERS}[`\"']?(?P<main>main)[`\"']?(?![\w/-])|"
    rf"(?P<other>(?!(?:up|back|straight|directly)\b){OTHER_WORD}(?:{S}{OTHER_WORD}){{0,5}}?)(?={S}to\b)"
    r"))?")
DESTINATION = (
    rf"(?:{S}(?:back{S}|up{S}|straight{S}|directly{S})?(?:to|onto|into){S}{DETERMINERS}{NAME % 'to'}"
    rf"(?:{S}(?!(?:branch|remote|repo|repository|on|at|in)\b){NAME % 'second'})?"
    rf"(?:{S}(?:branch|remote|repo|repository)\b)?"
    rf"(?:{S}(?:on|at|in){S}{DETERMINERS}{NAME % 'on'})?)?")
SOURCE = rf"(?:{S}from{S}{DETERMINERS}{NAME}(?:{S}branch\b)?)?"
# After a complete request comes a break, a smiley, the next number of a list
# typed on one line, or a connective; any other word ("push to main failed")
# makes it a report, not a request.
STOP = (rf"(?=[ \t]*(?:$|[\n.!?,;()—\u2600-\u27bf\U0001f300-\U0001faff]|[-–]{{1,2}}[ \t]|:-?\))|"
        rf"{S}(?:(?:{CONNECTIVES})\b|\d+[.)]{S}))")
WORDS_RE = re.compile(
    rf"{OBJECT}{SOURCE % 'source'}{DESTINATION}{SOURCE % 'late_source'}"
    rf"(?:{S}(?:{CLOSERS})\b)*{STOP}", ANY_CASE)
# With no branch or destination named, these may name one the reader cannot
# place ("push the work for feature"), or make an idiom ("push for more").
UNPLACED_RE = re.compile(rf"{S}(?:for|with|via|using)\b", ANY_CASE)

# --- The words before it ---------------------------------------------------

# "do NOT, under any circumstances, push", or a log's "failed to push":
# anywhere earlier in the sentence.
NEGATION_RE = re.compile(
    r"\b(?:don[’']?t|do\s+not|does\s+not|doesn[’']?t|never|no\s+need|not|"
    r"mustn[’']?t|shouldn[’']?t|can[’']?t|cannot|won[’']?t|avoid|"
    r"failed|unable|couldn[’']?t|could\s+not|rejected|refused|error)\b", ANY_CASE)
# "don't bother with a PR, just push": one clause rules out something else,
# and the next is the request. The clause may not name a push, and must say
# what it rules out, so "do NOT, ever, just push" still forbids.
JUST_PUSH_RE = re.compile(
    rf"\b(?:don[’']?t|do{S}not|not|no{S}need|can[’']?t|cannot|won[’']?t){S}(?!(?:ever|please|let|just)\b)"
    rf"(?:(?!push)[^,;:(—\n])+(?:[,;—]|[ \t][-–]{{1,2}})[ \t]*(?:(?:so|and|please){S})?just{S}$", ANY_CASE)
# Earlier in its clause: "Before you push to main, run the tests".
CONDITION_RE = re.compile(
    r"\b(?:before|after|until|till|without|unless|if|when|whether|once)\b", ANY_CASE)
# A step the person keeps to themself, before ("once I approve, push") or
# after ("push once I approve") the request.
OWN_APPROVAL = (
    r"\b(?:(?:get|seek|request|await|pending|subject\s+to|with)\s+(?:my\s+)?|(?:needs?|given|without)\s+my\s+)"
    r"(?:approval|permission|sign[- ]?off|ok|okay|go[- ]?ahead|review|confirmation|say[- ]?so)\b|"
    r"\b(?:show|send|tell|let)\s+me\b(?!\s+(?:know|wh\w+|how|if)\b)[^.,;\n]{0,60}\bfirst\b")
OWN_STEP = (rf"{OWN_APPROVAL}|"
            r"\b(?:if|when|whenever|once|after|until|unless|as\s+soon\s+as)\s+"
            r"(?:(?:I|my|we\s+(?:agree|decide|review|talk|discuss)|"
            r"we[’']?(?:ve|\s+have)\s+(?:agreed|decided|reviewed|talked|discussed))\b|"
            r"you\s+(?:hear|get)\b|(?:asked|told|approved)\b|[^,;]{0,80}?\band\s+I\b)|"
            r"\b(?:ask|check\s+with)\s+me\b|\bwait\s+for\s+(?:me|my)\b")
OWN_STEP_RE = re.compile(OWN_STEP, ANY_CASE)
LATER = r"(?:later|tomorrow|tonight|eventually|someday|soon|at\s+some\s+point|next\s+(?:week|month|time))"
LATER_RE = re.compile(rf"(?:^|[,;(])\s*(?:(?:and|then|but|so)\s+)?{LATER}\b", ANY_CASE)
# Someone else's words.
REPORTED_RE = re.compile(r"(?<!\bI )\b(?:says|said|reads|wrote|told\s+(?:me|us|them|him|her))\b", ANY_CASE)
# A few words or a list mark that may open a clause; bounded, to keep matching fast.
LEAD = (r"(?:(?:hey|hi|yes|yeah|yep|ok|okay|sure|thanks|alright|now|then|next|also|and|so|but|well|first|"
        r"finally|lastly|just|please|pls|plz|plus|lgtm|awesome|cool|great|perfect|nice|good)\b[ \t]*|"
        r"-[ \t]+){0,6}")
# "Nice push!" praises a push; "nice, push it" and "awesome push main" ask.
PRAISES_RE = re.compile(rf"\b(?:awesome|cool|great|perfect|nice|good){S}$", ANY_CASE)
ADVERBS = rf"(?:(?:please|just|also|now|then|finally|simply|again){S})*"
POLITE = rf"(?:(?:can|could){S}(?:you|u)|(?:would|will){S}you{S}please)"
# Words that ask, at the start of a clause.
ASKS = (
    rf"(?:{POLITE}|please|let[’']?s|feel{S}free{S}to|go{S}(?:ahead|on){S}and|"
    rf"go{S}ahead{S}with{S}(?:the|that|this|your)|make{S}sure{S}(?:to|you)|remember{S}to|"
    rf"you{S}(?:can|may|should)|you(?:[’']re|{S}are){S}(?:ok|okay|free|clear|cleared|allowed){S}to|"
    rf"it(?:[’']?s|{S}is){S}(?:ok|okay|fine){S}to|"
    rf"I(?:[’']d|{S}would)?{S}(?:want|need|like){S}you{S}to|"
    rf"I{S}said(?:{S}to)?|I{S}(?:told|asked){S}you{S}to|"
    rf"allow(?:{S}(?:a|the|this|that|your))?)")
# What may stand before a colon, or introduce a list, that holds the request:
# "Next steps:", "Do the following:". Any other introduction ("Dana:", "The
# docs say:", "Explain these prompts:") may show the words, not ask with them.
INTRODUCES_RE = re.compile(
    rf"[ \t]*{LEAD}(?:do{S}(?:the{S}following|this|these|that|all)\b[^:]{{0,30}}|"
    rf"(?:(?:the|my|your|a|\d+|one|two|three|four|few|couple|of|more|next|last|final|remaining|"
    rf"other){S})*(?:things?|steps?|tasks?|work)(?:{S}(?:for{S}you|to{S}do|left|now))?)?[ \t]*:", ANY_CASE)
DIRECT_RE = re.compile(rf"[ \t]*{LEAD}(?:{ASKS}{S})?(?:go{S}ahead{S}and{S})?{ADVERBS}", ANY_CASE)
ASKS_FIRST_RE = re.compile(rf"[ \t]*{LEAD}{ASKS}\b", ANY_CASE)
POLITE_RE = re.compile(rf"[ \t]*{LEAD}{POLITE}\b", ANY_CASE)
# "<words> so push", "<words> please push", "<words> go ahead and push".
URGED_RE = re.compile(
    rf"\b(?:so|please|go{S}ahead{S}and){S}(?:{ASKS}{S})?{ADVERBS}$", ANY_CASE)
# "fix the typo and push": an instruction the push continues.
JOINED_RE = re.compile(rf"\b(?:and|then){S}{ADVERBS}$", ANY_CASE)
# The "and" joins the push to a step inside the instruction, not to the
# instruction: "a script to commit and push", "runs on commit and push".
INNER_STEP_RE = re.compile(
    rf"\b(?:I|you|we|they|he|she|is|was|to|that|which|who|will|can|could|should|would|must|may|"
    rf"on|of|about|every|each|between|for|labell?ed|called|named|"
    rf"(?:bot|agent|hook|script|job|session|workflow|step)s?){S}(?:the{S})?"
    rf"(?:commit|merge|build|test|rebase|squash|tag|pull|fetch|deploy|release|publish)(?:e?s)?{S}"
    rf"(?:and|then){S}{ADVERBS}$", ANY_CASE)
# An instruction starts with its verb, so these starts make a statement:
# "We commit and push to main", "The build and push".
STATEMENT_RE = re.compile(
    rf"[ \t]*{LEAD}(?:(?:the|an?|this|that|these|those|my|our|your|their|his|her|its|I|we|they|he|"
    rf"she|it|you|there|no|nobody|someone|everyone|people|some|any|every|only|agents?|users?|let{S}me)\b|"
    rf"(?:I|we|they|he|she|it|you)[’']|"
    rf"[\w-]+{S}(?:should|must|can|may|will|would|could|might|does|did|has|had|is|are|was|were)\b)",
    ANY_CASE)
# "I'll go ahead and push": the person does it.
SPEAKER_ACTS_RE = re.compile(
    rf"\b(?:I|we|they|he|she)(?:[’'](?:ll|m|re)|{S}(?:will|am|can|could|should|may|might))\b", ANY_CASE)
# A sentence that starts so asks for none of the steps it goes on to list:
# "We test, commit, and push to main", "Before you tag, and push, ask".
LISTS_RE = re.compile(
    rf"[ \t]*{LEAD}(?:(?:we|they|he|she|nobody|no{S}one|people|everyone)\b(?![’'])|before\b|"
    rf"I{S}(?:usually|always|normally|often|already)\b)", ANY_CASE)
# An instruction to talk or think about the steps, not to do them.
DISCUSSES_RE = re.compile(
    r"\b(?:how|why|whether|explain|describe|summari[sz]e|remind|compare|consider|plan|prepare|"
    r"get\s+ready|wait|delay|simulate|investigate|look\s+into|title|(?:tell|show)\s+(?:me|us))\b", ANY_CASE)
QUESTION = (
    r"(?:what(?:[’']?s)?|why|how|who(?:[’']?s)?|where|which|"
    rf"when{S}(?:will|do|did|should|can|is|are|was|were)|"
    r"should|shall|did|does|is|are|was|were|has|am|might|must|can|could|would|"
    rf"(?:do|have|had|may|will){S}(?:I|we|you|they|it|he|she))\b")
QUESTION_RE = re.compile(rf"[ \t]*{LEAD}{QUESTION}", ANY_CASE)

# --- The words after it ----------------------------------------------------

OR_RE = re.compile(r"[\s,;(—–-]*or\b", ANY_CASE)
PUT_OFF_RE = re.compile(
    rf"[\s,;(—–-]*(?:(?:but|only|just|and)\s+)*(?:{OWN_STEP}|wait\s+until\s+I\b|{LATER}\b)", ANY_CASE)
# The words go on to limit the request or send it elsewhere, so what it names
# is no longer the whole of it: "push it, but not to main", "push it (to
# feature)", "push it as feature", "push everything but main".
NARROWS_RE = re.compile(
    r"[\s,;:(—–-]*(?:(?:(?:but|and|just|please)\b[\s,]*){0,4}(?:"
    r"not\b(?!\s+(?:the|an?|any|our|my)\s+(?!main\b|master\b|default\b))|only\b(?!\s+then\b)|"
    r"(?:to|on|onto|into|under)\s|"
    r"as\s+(?!(?:well|soon|long|discussed|agreed|planned|usual|requested|before|always|I|we|it|they|you|"
    r"there)\b|the\s+(?!(?:[\w./-]+\s+){1,2}branch\b))|"
    r"(?:use|using|via|through|with|by)\s+(?:an?|another)\s[^.;\n]{0,40}?\b(?:branch|fork|PR|pull\s+request)\b|"
    r"[\w./-]+\s+only[ \t]*(?:$|[.,;!?)\n]))|"
    r"(?:but|except)\s+(?:(?:the|our|my)\s+)?[\w./-]+(?:\s+branch)?[ \t]*(?:$|[.,;!?)\n])|"
    r"(?:the|an?|our|my)\s+(?:new\s+)?[\w./-]+\s+branch\b)", ANY_CASE)
# "push it, they said"
QUOTED_BEFORE_RE = re.compile(r"[ \t]*,[ \t]*(?!I\b)\w+[ \t]+(?:says|said)\b", ANY_CASE)
# In a polite question a condition asks what may happen: "Can you push to
# main if the tests fail?"
CONDITIONAL_RE = re.compile(rf"{S}(?:if|unless|while|when|once|with|without|before|after)\b", ANY_CASE)
# The start of a question later in the sentence, about something else.
NEXT_QUESTION_RE = re.compile(
    rf"(?:[,;(]|—|[ \t][-–]{{1,2}}|\b(?:and|then|but|also|plus|so)\b)[ \t]*{LEAD}"
    rf"(?P<question>(?:{QUESTION}|(?:tell{S}me|let{S}me{S}know)\b).*)", ANY_CASE)
# A question that is, or may be, about the push after all: "is that safe?",
# "what do you think?", "should we?", "why?".
ABOUT_PUSH_RE = re.compile(
    rf"(?:(?:is|was|would|will|does|did|can|could|should){S}(?:that|this|it)\b|"
    rf"(?:are|is){S}(?:we|you)\b[^?]{{0,30}}?\b(?:ok|okay|fine|alright|good|allowed|sure)\b|"
    rf"what{S}do{S}you{S}think|\w+[ \t]*\?|\w+{S}(?:I|we|you)[ \t]*\?|"
    rf"(?:should|shall|can|could|may|do){S}(?:I|we)\b[^?]*\b(?:push|wait|hold)\b)", ANY_CASE)

# A sentence that only asks about the one before it: "push to main. Is that
# ok?". It must end there, so "Is it ok to start ticket 170?" does not count.
ASKS_BACK_RE = re.compile(
    rf"\s*{LEAD}(?:is{S}(?:that|this|it){S}(?:ok|okay|fine|safe|alright|allowed|right|wise|a{S}good{S}idea)"
    rf"(?:{S}with{S}you)?|ok|okay|right|agreed?|thoughts|good{S}idea|sound{S}good|should{S}(?:I|we)|"
    rf"what{S}do{S}you{S}think)?[ \t]*\?", ANY_CASE)

# Words that take the request back, or put it off, at the start of any later
# clause or sentence. Each must be about the push, not about the next task:
# "Hold off." but not "Hold off on ticket 170."
CLAUSE_START = r"(?:[.!?,;:(—\n]|[ \t][-–]{1,2}[ \t])\s*"
ASIDE = r"(?:(?:hmm+|oops|sorry|but|actually|and|no|oh|ok|just|well|please)\b[\s,.]*){0,4}"
ENDED = r"(?:\s+(?:then|though|please|now|for\s+now|sorry))?[ \t]*(?:[.,;!)\n]|$)"
WITHDRAWS_RE = re.compile(
    rf"\b(?:(?:don[’']?t|do\s+not)(?:\s+(?:actually\s+)?do\s+(?:that|it))?|never\s*mind(?:\s+(?:that|it))?){ENDED}|"
    rf"{CLAUSE_START}{ASIDE}(?:"
    rf"(?:no|not|wait|stop|(?:just\s+)?kidding|jk|nvm|hold\s+(?:on|off|that|it)|"
    r"(?:forget|ignore|scrap|scratch|undo|disregard|cancel|leave|skip|drop)(?:\s+(?:that|it|this))?|"
    rf"hold\s+that\s+thought|(?:use|on|to|into)\s+an?\s+(?:[\w-]+\s+)?branch){ENDED}|"
    r"correction\b|I[’']ll\s+(?:tell\s+you|say|let\s+you\s+know)\s+when\b|"
    rf"(?:(?:only|not)\s+(?:{OWN_STEP})|{OWN_APPROVAL}|only\s+(?:to|on)\b)|"
    r"not\s+(?:yet|now|today|really|until|before|to|on|onto|into)\b|"
    r"(?:ask|check\s+with)\s+me\s+(?:first|before\s+(?:you|that|doing|pushing))\b|"
    r"wait\s+(?:(?:for|until)\s+(?:me|my|I)|let\s+me|no|a|one)\b|"
    r"hold\s+on\s+(?:a|one|let|there|until|while)\b|"
    r"let[’']?s\s+not\b|on\s+(?:second\s+thoughts?|reflection)\b|do\s+nothing\b|"
    r"(?:I(?:[’']ve)?\s+)?changed\s+my\s+mind\b|I\s+meant?\b(?!\s+(?:it|that)\b)|"
    r"wrong\s+(?:window|chat|tab|branch|session|repo)\b|"
    r"(?:open|make|create|raise|use|send|do)\b[^.,;\n]{0,40}\b(?:PR|pull\s+request|branch|fork)\s+instead\b)|"
    rf"{CLAUSE_START}(?:but\s+)?actually\b[\s,]*(?:no|not|wait|(?:leave|hold)\s+(?:it|that|on|off)|"
    r"(?:open|use|make)\s+an?\s+(?:[\w-]+\s+)?(?:PR|pull\s+request|branch|fork))\b", ANY_CASE)
FORBIDS_RE = re.compile(r"\b(?:don[’']?t|do\s+not|never|not)\s+(?:\w+\s+)?$", ANY_CASE)
FORBIDS_ANY_RE = re.compile(rf"{S}(?:(?:it|this|that){S})?(?:yet|anything)\b", ANY_CASE)
CLAUSE_END_RE = re.compile(r"[ \t]*(?:$|[\n.!?,;)])")


def push_requests(text: str) -> list[tuple[dict, str]]:
    """Each push `text` asks for, once, with the words that ask. A request is
    `{"branch", "to", "force"}`: `branch` the branch named as what to push,
    or None; `to` the destination as written, or None, with a remote and a
    branch joined as `<remote>/<branch>`; `force` whether it says "force"."""

    typed = _typed(text)
    ends = [match.end() for match in SENTENCE_END_RE.finditer(typed)]
    found: list[tuple[dict, str, int]] = []
    for verb in VERB_RE.finditer(typed):
        index = bisect_right(ends, verb.start())
        sentence_start = ends[index - 1] if index else 0
        sentence_end = ends[index] if index < len(ends) else len(typed)
        if max(verb.start() - sentence_start, sentence_end - verb.end()) > MAX_SENTENCE:
            continue
        head = typed[sentence_start:verb.start()]
        words = WORDS_RE.match(typed, verb.end())
        request = _request(verb, words) if words else None
        if FORBIDS_RE.search(head):
            found = [entry for entry in found if not _forbids(
                typed, verb.end(), words and words.end(), request, entry[0])]
        elif (request and (request["branch"] or request["to"]
                           or not UNPLACED_RE.match(typed, words.end()))
              and not (PRAISES_RE.search(head) and not request["branch"] and not words.group("thing"))
              and _is_asked(head, _introduction(typed, sentence_start))
              and _stands(typed[words.end():sentence_end], typed[words.end():], head)):
            found.append((request, typed[verb.start():words.end()].replace("`", ""), words.end()))
    taken_back = max((match.start() for match in WITHDRAWS_RE.finditer(typed)), default=-1)
    requests: list[tuple[dict, str]] = []
    for request, phrase, end in found:
        if end > taken_back and request not in [kept for kept, _ in requests]:
            requests.append((request, phrase))
    return requests


def _typed(text: str) -> str:
    """`text` with one kind of line break and space, what the person only
    shows blanked, emphasis marks dropped, every list mark a dash, and
    wrapped lines joined."""

    blank = lambda match: re.sub(r"[^\n]", " ", match.group(0))
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    text = MISTYPED_APOSTROPHE_RE.sub("'", text)
    for shown in SHOWN_RES:
        text = shown.sub(blank, text)
    text = QUOTED_SPAN_RE.sub(
        lambda match: blank(match) if "push" in match.group(0).lower() else match.group(0), text)
    text = LIST_MARK_RE.sub(r"\1-", text).replace("*", "")
    return WRAPPED_RE.sub(r"\1 ", text)


def _request(verb: re.Match, words: re.Match) -> dict:
    """What the words matched after `verb` name."""

    branch = next(filter(None, words.group("named", "main", "other", "source", "late_source")), None)
    to, second, remote = words.group("to"), words.group("second"), words.group("on")
    if to and (second or remote):
        to = f"{remote}/{to}" if remote else f"{to}/{second}"
    return {"branch": branch and branch.strip("`\"' \t"), "to": to,
            "force": bool(verb.group("force"))}


def _introduction(typed: str, start: int) -> str:
    """The line ending in a colon that introduces the line at `start`: the
    one just above it, or above the list it is an item of; else nothing."""

    in_list = bool(LIST_ITEM_RE.match(typed, start))
    for line in reversed(typed[max(0, start - MAX_SENTENCE):start].splitlines()):
        if line.strip() and not (in_list and LIST_ITEM_RE.match(line)):
            return line.strip() if line.rstrip().endswith(":") else ""
    return ""


def _is_asked(head: str, introduction: str) -> bool:
    """Whether `head`, the sentence up to the push, asks for the push, given
    the `introduction` it stands under."""

    just_push = JUST_PUSH_RE.search(head)
    if NEGATION_RE.search(introduction) or NEGATION_RE.search(
            head[:just_push.start()] if just_push else head):
        return False
    if any(told.search(said) for told in (OWN_STEP_RE, LATER_RE, REPORTED_RE)
           for said in (introduction, head)):
        return False
    breaks = [match.end() for match in CLAUSE_BREAK_RE.finditer(head)]
    clause = head[breaks[-1]:] if breaks else head
    starts = [head[start:] for start in [0, *breaks]]
    if CONDITION_RE.search(clause):
        return False
    colon = COLON_RE.match(head)
    if any(line and not INTRODUCES_RE.fullmatch(line)
           for line in (introduction, colon and colon.group(0))):
        return False
    if any(QUESTION_RE.match(part) and not POLITE_RE.match(part) for part in [introduction, *starts]):
        return False
    if DIRECT_RE.fullmatch(clause):
        # ", and push" continues what the sentence started; ", push" may only
        # add to a question about it: "Can you explain, in short, push?"
        joined = JOINED_RE.search(clause)
        return not (LISTS_RE.match(head) if joined else any(
            asks and DISCUSSES_RE.match(part, asks.end() + 1)
            for part in starts for asks in [POLITE_RE.match(part)]))
    if URGED_RE.search(clause):
        return not SPEAKER_ACTS_RE.search(clause)
    asks = ASKS_FIRST_RE.match(clause)
    instruction = clause[asks.end():] if asks else clause
    return bool(JOINED_RE.search(instruction)) and not (
        INNER_STEP_RE.search(instruction) or DISCUSSES_RE.search(instruction)
        or (not asks and STATEMENT_RE.match(instruction)))


def _stands(rest: str, after: str, head: str) -> bool:
    """Whether the request still stands after the `rest` of its sentence;
    `after` is all the text that follows it, and `head` what came before."""

    if any(undoes.match(after) for undoes in (OR_RE, PUT_OFF_RE, NARROWS_RE, QUOTED_BEFORE_RE)):
        return False
    if ASKS_BACK_RE.match(after[len(rest):]):
        return False
    if not rest.rstrip().endswith("?"):
        return True
    question = NEXT_QUESTION_RE.search(rest)
    if question:
        return not ABOUT_PUSH_RE.match(question.group("question"))
    # The question holds the push itself, so it must be one that asks for it.
    polite = any(POLITE_RE.match(head[start:]) for start in
                 [0, *(match.end() for match in CLAUSE_BREAK_RE.finditer(head))])
    return polite and not CONDITIONAL_RE.match(rest)


def _forbids(typed: str, verb_end: int, words_end: int | None, forbidden: dict | None,
             asked: dict) -> bool:
    """Whether "don't push <words>" takes back the earlier request `asked`: it
    names nothing, or the same place. "don't force-push" leaves a plain push
    standing, and so do words that name something else ("the tags")."""

    if FORBIDS_ANY_RE.match(typed, verb_end):
        return True
    if (forbidden is None or not CLAUSE_END_RE.match(typed, words_end)
            or (forbidden["force"] and not asked["force"])):
        return False
    names = [{str(request[key]).lower().rpartition("/")[2] for key in ("branch", "to") if request[key]}
             for request in (forbidden, asked)]
    return not names[0] or not names[1] or bool(names[0] & names[1])
