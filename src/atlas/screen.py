"""Language-model screening of judgment-based inclusion criteria (README 2.6)."""

from __future__ import annotations

import json
import os

from openai import OpenAI

MODEL = os.environ.get("OPENAI_MODEL", "gpt-6.1-sol")
REASONING_EFFORT = os.environ.get("OPENAI_REASONING_EFFORT", "medium")
MAX_CHARS = 12000

COMMON = """You are screening documents for a research study on K–3 reading in the United States.

A document is ELIGIBLE only if ALL of the following hold:
- It is written in English.
- It concerns K–3 reading development or instruction in the United States. A document concerns K–3 reading if its primary focus is children in kindergarten through grade 3 or beginning readers. For studies, the participants and the reading outcomes must be in prekindergarten through grade 3. Studies that use early measures only to predict reading in grade 4 or later, or that focus mainly on older students, are NOT eligible.
- {corpus_rule}

Borderline documents are NOT eligible. If you are unsure, answer not eligible."""

CORPUS_RULES = {
    "scholarly": (
        "It is either an empirical article (it reports original data collection or analysis) "
        "or a practitioner article that describes specific reading instruction methods and "
        "cites the research evidence for them. Personal, reflective, or narrative accounts of "
        "a teacher's own classroom, and articles whose main aim is something other than "
        "reading instruction (for example, a social justice or civics agenda), are NOT "
        "eligible as practitioner articles. Practitioner articles must explain their methods "
        "in depth; tip lists and quick-ideas pieces (for example, \"ten quick ways to...\") are "
        "NOT eligible. "
        "Studies mainly evaluating an app, software, game, or commercial product are NOT "
        "eligible. "
        "Publication in a peer-reviewed journal (listed in the Directory of Open Access "
        "Journals or as an OpenAlex core source) has already been verified from source metadata; do not judge peer-review "
        "status from the text. Editorials, opinion pieces, dissertations, literature reviews, "
        "meta-analyses, and conceptual or theoretical papers that do not describe "
        "instructional approaches are NOT eligible. "
        "Studies conducted entirely outside the United States are NOT eligible. "
        "Studies of teachers (teacher preparation, teacher knowledge, or professional "
        "development) meet the K–3 condition if they concern teaching reading in "
        "prekindergarten through grade 3. "
        "The study must be mainly about reading instruction or reading development in school "
        "or classroom settings. Reading development includes its component skills: phonemic "
        "awareness, phonics, fluency, vocabulary, comprehension, oral language, motivation and "
        "engagement, reading assessment, writing and spelling, and the reading development of "
        "bilingual and English language learners. "
        "Studies mainly about developmental psychology, cognition, or "
        "general child development, in which reading is one outcome among others, are NOT "
        "eligible. Neuroscience, brain-imaging, and genetics studies are NOT eligible, even "
        "when reading is the main outcome."
    ),
    "press": (
        "It is a reported news article concerning reading instruction. Opinion pieces, "
        "commentary, op-eds, letters, sponsored content, and advertisements are NOT eligible. "
        "For news articles, the K–3 condition is met if the article is mainly about reading "
        "development or instruction in the early or elementary grades, or about beginning "
        "readers, including the preparation or professional development of the teachers who "
        "teach them; it need not name specific grades. Articles mainly about middle or high "
        "school, adult literacy, or education politics without a focus on reading development "
        "or instruction are NOT eligible. Articles mainly about a product, app, media program, "
        "company, or fundraising campaign, even one for children's reading, are NOT eligible."
    ),
    "legislation": (
        "It is an enacted bill that concerns reading or literacy. Enactment has already been "
        "verified from source metadata. A bill is eligible if its primary purpose is reading or "
        "literacy (including dyslexia and reading-difficulty bills), OR if it contains a named or "
        "substantive reading or literacy act or part (for example, a \"Reads Act\" or \"Right to "
        "Read Act\") even when that part sits inside a larger or omnibus bill. For legislation, "
        "the K–3 condition is met if the bill's reading provisions apply to students in "
        "kindergarten through grade 3, even if they also apply to other grades. Budget and "
        "appropriations bills that only fund programs without setting reading policy, and bills "
        "whose reading provisions are only incidental, are NOT eligible. Failed or pending bills "
        "are NOT eligible."
    ),
    "agency": (
        "It is an official instructional standard, regulation, or literacy guidance document "
        "issued by a state educational agency. Unofficial third-party summaries are NOT eligible. "
        "Documents setting requirements for the preparation, licensure, or certification of "
        "teachers of reading in prekindergarten through grade 3 meet the K–3 condition, and "
        "state teacher licensing boards count as state educational agencies."
    ),
}

# The conceptual supplement (README 2.8) has its own frame: authors may be from any country,
# and the document is a commentary or review rather than a study.
CONCEPTUAL = """You are screening documents for a research study on the science of reading.

A document is ELIGIBLE only if ALL of the following hold:
- It is written in English.
- It is a conceptual, theoretical, review, or commentary article (including narrative research reviews, position papers, and critiques) whose main subject is the science of reading: its research base, its definition, the debates about it, or its implications for teaching beginning readers (prekindergarten through grade 3), including reading policy and teacher preparation. Authors may be from any country.
- Empirical studies that report original data collection or analysis are NOT eligible. Statistical meta-analyses are NOT eligible. Short editorials, issue introductions, columns, interviews, book reviews, conference abstracts, corrections, and dissertations are NOT eligible. Articles mainly about adolescent or adult reading are NOT eligible.
- Publication in a peer-reviewed journal has already been verified from source metadata; do not judge peer-review status from the text.

Borderline documents are NOT eligible. If you are unsure, answer not eligible."""

RESPONSE_FORMAT = """Respond with JSON only:
{"eligible": true or false, "criterion": "<the criterion that failed, or \\"all met\\">", "reason": "<one sentence>"}"""

_client: OpenAI | None = None


def screen(corpus: str, title: str, text: str, max_chars: int = MAX_CHARS) -> dict:
    """Return {"eligible": bool, "criterion": str, "reason": str, "model": str}."""
    global _client
    if _client is None:
        _client = OpenAI()
    frame = CONCEPTUAL if corpus == "scholarly_conceptual" else COMMON.format(
        corpus_rule=CORPUS_RULES[corpus])
    system = frame + "\n\n" + RESPONSE_FORMAT
    user = f"Screen this document and respond in JSON.\n\nTitle: {title}\n\nText:\n{text[:max_chars]}"
    resp = _client.responses.create(
        model=MODEL,
        instructions=system,
        input=user,
        reasoning={"effort": REASONING_EFFORT},
        text={"format": {"type": "json_object"}},
    )
    result = json.loads(resp.output_text)
    return {
        "eligible": bool(result.get("eligible")),
        "criterion": str(result.get("criterion", "")),
        "reason": str(result.get("reason", "")),
        "model": f"{MODEL} ({REASONING_EFFORT})",
    }
