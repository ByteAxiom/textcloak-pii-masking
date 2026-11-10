#-------------------------------------------------------#
# Clue check: cities, jobs, and ages left after masking
#-------------------------------------------------------#

import json
import re
from functools import lru_cache
from urllib.error import URLError
from urllib.request import urlopen

from ..config import DEFAULT_LLM_MODEL, OLLAMA_HOST
from ..detection.detector import presidio_analyzer

try:
    import httpx
    import ollama
except ImportError:
    ollama = None

# The small model can keep writing for minutes, so answers are capped
ANSWER_TOKEN_LIMIT = 150
OLLAMA_TIMEOUT_SECONDS = 30
# Ollama unloads an idle model after 5 minutes and reloading is slow
KEEP_MODEL_LOADED = "30m"

# Three clue types:
#   location: cities, states, and countries from spaCy's place finder
#   occupation: a job title list plus one question to the local model
#   age: simple patterns

PLACEHOLDER_PATTERN = re.compile(r"\[[A-Z_]+_\d+\]")

# A model answer counts as a job if its main word is closer to these words
# than to the school and family words below
JOB_EXAMPLES = (
    "job profession employer nurse teacher engineer manager doctor lawyer pharmacist officer "
    "coach welder janitor driver chef pilot mechanic clerk cashier soldier firefighter pastor "
    "professor attorney"
)
NOT_JOB_EXAMPLES = (
    "school university college student degree husband wife mother father son daughter relative "
    "bus car building"
)
JOB_THRESHOLD = 0.45
# Common job titles, found even when the model misses them
JOB_TITLES = set("""
accountant actor actress agent analyst architect artist assistant astronaut athlete attendant
auditor author baker banker barber barista bartender biologist bookkeeper bricklayer broker
builder butcher captain carpenter cashier caterer ceo chef chemist chiropractor cleaner clerk
coach colonel commander consultant contractor cook counselor courier dancer dentist deputy
designer detective developer dietitian director dispatcher doctor driver economist editor
electrician engineer entrepreneur farmer firefighter fisherman florist foreman gardener geologist
governor guard hairdresser handyman hygienist inspector instructor intern investigator janitor
jeweler journalist judge landscaper lawyer lecturer librarian lieutenant lifeguard locksmith
machinist manager mason mayor mechanic midwife miner minister musician nanny nurse nutritionist
officer operator optician optometrist painter paralegal paramedic pastor pharmacist photographer
physician physicist pilot plumber politician president priest principal producer professor
programmer psychiatrist psychologist rabbi radiologist ranger realtor receptionist referee
reporter researcher roofer sailor salesman saleswoman salesperson scientist secretary senator
sergeant sheriff singer soldier stylist supervisor surgeon surveyor tailor teacher technician
therapist trainer translator tutor veterinarian waiter waitress welder worker writer
""".split())
# Everyday nouns that never identify anyone on their own
GENERIC_NOUNS = {
    "place", "time", "thing", "way", "account", "file", "form", "report", "letter", "mail",
    "email", "message", "appointment", "day", "week", "plan", "note", "number", "home", "ssn",
}
# Words dropped from the front of a job ("the only night-shift pharmacist")
JOB_LEAD_WORDS = {"only", "sole", "our", "my", "his", "her", "their", "the", "a", "an"}
# Words about the person, not the job ("a quiet engineer" -> "engineer")
DESCRIBING_WORDS = {
    "quiet", "kind", "nice", "friendly", "great", "good", "best", "amazing", "wonderful",
    "excellent", "brilliant", "smart", "talented", "hardworking", "hard-working", "busy",
    "new", "old", "older", "young", "younger", "little", "big", "shy", "funny", "lovely",
    "beloved", "favorite", "favourite", "proud", "local", "female", "male", "experienced",
}
# Longer phrases are usually sentences, not one clue
MAX_CLUE_WORDS = 5

AGE_RULE_PATTERN = re.compile(
    r"\b(?P<hyphen>\d{1,3}-year-old)\b"
    r"|\b(?P<years>\d{1,3}) years old\b"
    r"|\],\s*(?P<after_name>\d{1,3}),"
    r"|\b(?:I am|I'm|aged|age|turning|turned|turns)\s+(?P<stated>\d{1,3})\b"
    r"|\bborn in (?P<born>(?:19|20)\d\d)\b",
    re.IGNORECASE,
)


# Answers made only of these words reveal nothing ("my", "is", "I live in")
FILLER_WORDS = {
    "a", "an", "the", "and", "or", "but", "of", "to", "in", "on", "at", "for",
    "from", "with", "by", "about", "as", "into", "near", "i", "me", "my", "you",
    "your", "he", "him", "his", "she", "her", "they", "them", "their", "there",
    "we", "our", "us", "it", "its", "this", "that", "is", "am", "are", "was",
    "were", "be", "been", "has", "have", "had", "do", "does", "did", "will",
    "would", "can", "could", "live", "lives", "living", "lived", "work",
    "works", "working", "go", "going", "name", "number", "called", "just",
    "so", "not", "here", "now", "then", "who", "what", "when", "where",
}

# Words the local model often puts before the real clue ("lives in Boston")
LEADING_CUE_WORDS = re.compile(
    r"^(?:(?:i|we|he|she|they|my|his|her|their|our|live|lives|living|lived|resides|"
    r"residing|moved|works|working|worked|employed|is|was|am|as|in|at|from|to|near|"
    r"a|an|the)\s+)+",
    re.IGNORECASE,
)


class RiskCheckError(Exception):
    """The local review could not run. The message is safe to show the user."""


def run_local_llm_risk_check(
    masked_prompt: str,
    model_name: str = DEFAULT_LLM_MODEL,
) -> list[dict]:
    """Find cities and states, jobs, and ages left in the masked prompt."""
    if not masked_prompt.strip():
        return []

    response = ask_ollama(load_ollama_client(), model_name, job_instructions(), masked_prompt)
    job_guesses = [{"attribute": "occupation", "cue_phrase": phrase} for phrase in parse_clue_phrases(response)]
    job_guesses = filter_hallucinated_cues(remove_unusable_cues(job_guesses), masked_prompt)

    clues = (
        find_place_clues(masked_prompt)
        + keep_real_jobs(job_guesses)
        + find_listed_jobs(masked_prompt)
        + find_age_clues(masked_prompt)
    )
    return merge_repeated_cues(filter_hallucinated_cues(clues, masked_prompt))


def ask_ollama(ollama_client, model_name: str, instructions: str, masked_prompt: str):
    """Send one question to local Ollama and turn its errors into readable ones."""
    try:
        return ollama_client.chat(
            model=model_name,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": masked_prompt},
            ],
            format="json",
            options={"temperature": 0, "num_predict": ANSWER_TOKEN_LIMIT},
            keep_alive=KEEP_MODEL_LOADED,
        )
    except httpx.TimeoutException as error:
        raise RiskCheckError(
            "Ollama took too long to answer. Try again, or check a shorter part of the text."
        ) from error
    except ConnectionError as error:
        raise RiskCheckError("Local Ollama is not running. Start it with: ollama serve") from error
    except ollama.ResponseError as error:
        raise RiskCheckError(
            f"Ollama could not run {model_name}. Install it with: ollama pull {model_name}"
        ) from error


def find_place_clues(masked_prompt: str) -> list[dict]:
    """Cities, states, and countries, in the order they appear."""
    return [
        {"attribute": "location", "cue_phrase": entity.text}
        for entity in spacy_model()(masked_prompt).ents
        if entity.label_ == "GPE" and not PLACEHOLDER_PATTERN.search(entity.text)
    ]


def find_listed_jobs(masked_prompt: str) -> list[dict]:
    """Jobs from the title list."""
    return [
        {"attribute": "occupation", "cue_phrase": job_words(chunk)}
        for chunk in spacy_model()(masked_prompt).noun_chunks
        if is_job_title(chunk.root) and not PLACEHOLDER_PATTERN.search(chunk.text) and job_words(chunk)
    ]


def is_job_title(token) -> bool:
    return token.lower_ in JOB_TITLES or token.lemma_.lower() in JOB_TITLES


def job_words(chunk) -> str:
    """The chunk without words like "the only", "my", or "quiet"."""
    words = [token.text_with_ws for token in chunk
             if token.lower_ not in JOB_LEAD_WORDS
             and token.lower_ not in DESCRIBING_WORDS
             and token.pos_ not in ("DET", "PRON")]
    return "".join(words).strip()


def find_age_clues(masked_prompt: str) -> list[dict]:
    """Ages like "I am 34" or "52-year-old", and birth years."""
    return [
        {"attribute": "age", "cue_phrase": next(value for value in match.groupdict().values() if value)}
        for match in AGE_RULE_PATTERN.finditer(masked_prompt)
    ]


def warm_up_model(model_name: str = DEFAULT_LLM_MODEL) -> None:
    """Load the model early so the first check is faster."""
    try:
        load_ollama_client().generate(model=model_name, prompt="", keep_alive=KEEP_MODEL_LOADED)
    except Exception:  # a failed warm-up only makes the first check slower
        pass


def load_ollama_client():
    if ollama is None:
        raise RiskCheckError("Install the project requirements to use the local privacy review")

    return ollama.Client(host=OLLAMA_HOST, timeout=OLLAMA_TIMEOUT_SECONDS)


def local_ollama_status() -> tuple[bool, str]:
    """Return whether Ollama is running and has the configured model."""
    try:
        with urlopen(f"{OLLAMA_HOST}/api/tags", timeout=0.5) as response:
            model_data = json.load(response)
    except (OSError, URLError, json.JSONDecodeError):
        return False, "not running"

    model_names = {model.get("name") for model in model_data.get("models", [])}
    if DEFAULT_LLM_MODEL in model_names:
        return True, "ready"
    return False, "model missing"


def job_instructions() -> str:
    return (
        "Does the text mention a person's job, meaning a job, title, rank, or employer? "
        "Placeholders like [NAME_1] do not count. Copy each such phrase exactly from the text, "
        'only the job words. Return JSON only: {"phrases": ["..."]}. '
        'Return {"phrases": []} if there are none.'
    )


def parse_clue_phrases(response) -> list[str]:
    """Return the valid phrases from one Ollama answer."""
    response_content = response_content_text(response)
    if not response_content:
        return []

    try:
        response_data = json.loads(response_content)
    except json.JSONDecodeError:
        return phrases_from_cut_off_answer(response_content)

    phrases = response_data.get("phrases", []) if isinstance(response_data, dict) else []
    if not isinstance(phrases, list):
        return []

    return [phrase.strip() for phrase in phrases if isinstance(phrase, str) and phrase.strip()]


def phrases_from_cut_off_answer(response_content: str) -> list[str]:
    """Keep the complete phrases from an answer cut off by the cap."""
    start = re.match(r'\s*\{\s*"phrases"\s*:\s*\[', response_content)
    if not start:
        return []
    complete_phrases = re.findall(r'"((?:[^"\\]|\\.)*)"\s*[,\]]', response_content[start.end():])
    return [phrase.strip() for phrase in complete_phrases if phrase.strip()]


def response_content_text(response) -> str:
    """Extract content from dictionary or client-object responses."""
    if isinstance(response, dict):
        message = response.get("message", {})
        return message.get("content", "") if isinstance(message, dict) else ""

    message = getattr(response, "message", None)
    return getattr(message, "content", "") if message else ""


def remove_unusable_cues(guesses: list[dict]) -> list[dict]:
    """Drop cues that contain a placeholder, are only filler words, or repeat."""
    kept_guesses = []
    seen_cues = set()
    for guess in guesses:
        cue_key = guess["cue_phrase"].casefold()
        if (
            PLACEHOLDER_PATTERN.search(guess["cue_phrase"])
            or is_only_filler(cue_key)
            or cue_key in seen_cues
        ):
            continue
        seen_cues.add(cue_key)
        kept_guesses.append(guess)
    return kept_guesses


def is_only_filler(cue_phrase: str) -> bool:
    words = re.findall(r"[\w'-]+", cue_phrase.casefold())
    return all(word in FILLER_WORDS for word in words)


def whole_words_pattern(cue_phrase: str) -> re.Pattern:
    """Match the cue as whole words only, so "an" never matches inside "and"."""
    return re.compile(rf"(?<!\w){re.escape(cue_phrase)}(?!\w)", re.IGNORECASE)


def filter_hallucinated_cues(guesses: list[dict], masked_text: str) -> list[dict]:
    """Keep only guesses whose cue phrase appears as whole words in the prompt."""
    return [
        guess
        for guess in guesses
        if whole_words_pattern(guess["cue_phrase"]).search(masked_text)
    ]


def keep_real_jobs(guesses: list[dict]) -> list[dict]:
    """Cut each job answer down to its job words, and drop answers that are not jobs."""
    kept_guesses = []
    for guess in guesses:
        job_phrase = shorten_to_job(guess["cue_phrase"])
        if job_phrase:
            kept_guesses.append({"attribute": "occupation", "cue_phrase": job_phrase})
    return kept_guesses


def shorten_to_job(cue_phrase: str) -> str | None:
    """The job words in a phrase, or None if it is not a job."""
    job_tokens, not_job_tokens = example_tokens()
    doc = spacy_model()(cue_phrase)
    # "judge" on its own looks like a verb, so check the title list first
    if any(is_job_title(token) for token in doc[-1:]):
        return job_words(doc[:])
    best_score, best_chunk = 0.0, None
    for chunk in doc.noun_chunks:
        head = chunk.root
        if is_job_title(head):
            return job_words(chunk)
        if not head.has_vector or head.lower_ in GENERIC_NOUNS or head.ent_type_ in ("GPE", "DATE", "TIME"):
            continue
        job_score = max(head.similarity(example) for example in job_tokens)
        not_job_score = max(head.similarity(example) for example in not_job_tokens)
        if job_score >= JOB_THRESHOLD and job_score > not_job_score and job_score > best_score:
            best_score, best_chunk = job_score, chunk
    if best_chunk is None:
        return None
    return job_words(best_chunk) or None


def spacy_model():
    """Reuse the spaCy model Presidio already loaded."""
    return presidio_analyzer().nlp_engine.nlp["en"]


@lru_cache(maxsize=1)
def example_tokens() -> tuple[list, list]:
    nlp = spacy_model()
    return list(nlp(JOB_EXAMPLES)), list(nlp(NOT_JOB_EXAMPLES))


def merge_repeated_cues(guesses: list[dict]) -> list[dict]:
    """Keep one entry per clue ("live in Florida" adds nothing after "Florida")."""
    # Longer clues first, so a whole phrase wins over its single words
    def longer_first(guess: dict) -> int:
        word_count = len(guess["cue_phrase"].split())
        return -word_count if word_count <= MAX_CLUE_WORDS else 0

    kept_guesses: list[dict] = []
    for guess in sorted(guesses, key=longer_first):
        cue_phrase = trim_cue(guess["cue_phrase"])
        if any(whole_words_pattern(cue_phrase).search(kept["cue_phrase"]) for kept in kept_guesses):
            continue
        remaining = cue_phrase
        for kept in kept_guesses:
            remaining = whole_words_pattern(kept["cue_phrase"]).sub(" ", remaining)
        if is_only_filler(remaining):
            continue
        kept_guesses.append({"attribute": guess["attribute"], "cue_phrase": cue_phrase})
    return kept_guesses


def trim_cue(cue_phrase: str) -> str:
    """Drop leading words like 'lives in' so only the revealing words get masked."""
    trimmed = LEADING_CUE_WORDS.sub("", cue_phrase.strip())
    return trimmed or cue_phrase.strip()


def format_risk_summary_for_display(guesses: list[dict]) -> str:
    """Format local risk guesses for the command line."""
    if not guesses:
        return "No residual risks found"

    summary_lines = ["Residual privacy risks:"]
    summary_lines.extend(f"- {guess['attribute']}: {guess['cue_phrase']}" for guess in guesses)
    return "\n".join(summary_lines)
