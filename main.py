import argparse
import os
import re

import anthropic
from dotenv import load_dotenv


TOUCH_PATTERN = re.compile(
    r"(?:^|\n)"
    r"((?:Follow-Up |Follow Up )?"
    r"(?:Email|LinkedIn (?:DM|Connection Request|InMail|Message)|Call Script|Voicemail Script|Phone Call)"
    r"(?:\s+\d+)?)"
    r"\s*:\s*",
    re.IGNORECASE,
)

CHANNEL_MAP = {
    "email": "email",
    "follow-up email": "email",
    "follow up email": "email",
    "linkedin dm": "linkedin",
    "linkedin connection request": "linkedin",
    "linkedin inmail": "linkedin",
    "linkedin message": "linkedin",
    "call script": "phone",
    "voicemail script": "phone",
    "phone call": "phone",
}


def _normalize_channel(label: str) -> str:
    key = re.sub(r"\s*\d+$", "", label).strip().lower()
    return CHANNEL_MAP.get(key, "other")


def parse_sequence(raw_text: str) -> dict:
    matches = list(TOUCH_PATTERN.finditer(raw_text))

    touches = []
    for i, match in enumerate(matches):
        label = match.group(1).strip()
        content_start = match.end()
        content_end = matches[i + 1].start() if i + 1 < len(matches) else len(raw_text)
        content = raw_text[content_start:content_end].strip()

        touches.append({
            "touch_number": i + 1,
            "label": label,
            "channel": _normalize_channel(label),
            "content": content,
            "word_count": len(content.split()),
        })

    channels_used = list(dict.fromkeys(t["channel"] for t in touches))

    return {
        "total_touches": len(touches),
        "channels_used": channels_used,
        "touches": touches,
        "raw_text": raw_text,
    }


SYSTEM_PROMPT = (
    "You are a senior outbound sales strategist who has reviewed thousands of SDR "
    "sequences. You evaluate campaigns as a complete system — not just individual "
    "emails, but the full arc from first touch to close. You know what good looks "
    "like: sequences that build momentum, vary channels with purpose, escalate the "
    "offer, and give the prospect a reason to respond at every stage. You are direct "
    "and specific. When something is weak, you say exactly why and rewrite it "
    "completely. Your rewrites are not suggestions — they are ready to copy and paste "
    "as-is. Every rewrite you produce must be specific to the target ICP provided, "
    "not generic. Open with something that would catch that specific prospect's "
    "attention, not their name or company name."
)

USER_PROMPT_TEMPLATE = """\
Audit this outbound sequence targeting {target_icp}. Evaluate it as a complete \
system, then give me specific feedback and full rewrites for anything that's weak.

FULL SEQUENCE ({total_touches} touches across {channels_used}):
{formatted_sequence}

Provide the following audit:

## SEQUENCE OVERVIEW
In 3-4 sentences: what is the overall quality of this sequence? What's the biggest \
structural strength and the biggest structural weakness?

## WHAT'S WORKING
1-2 specific touches or patterns that are strong. Quote from the sequence. Explain \
specifically why they work for this ICP.

## WEAK TOUCHES
For every touch that has a meaningful problem, provide:
- Touch name and number
- Problem: what specifically is wrong. Be direct — "this opens with 'I hope this \
finds you well' which gets deleted before the second sentence" not "consider a \
stronger opener"
- Severity: Critical (will get ignored or deleted) / Moderate (misses an \
opportunity) / Minor (small improvement available)
- Rewrite: a full, copy-paste-ready replacement. Same channel, same timing in the \
sequence. Written specifically for {target_icp}. Must be noticeably better — \
tighter, more specific, clearer CTA. Do not open with the prospect's name or \
company name.

## SEQUENCE ARC
Zoom out from individual touches. Are there structural problems with the sequence \
as a whole?
- Does it repeat the same hook or angle across too many touches?
- Is there a logical progression from first touch to break-up?
- Are channels being used in the right order and with the right purpose?
- Is the sequence too long, too short, or about right for this ICP?
Give specific recommendations.

## CTA AUDIT
List every CTA in the sequence. For each, state: what it's asking for, whether \
it's appropriate for that stage, and what it should be instead if it's off.

## TOP 3 FIXES
If the SDR can only change 3 things before launching, what are they ranked by \
impact? Name the touch, describe the fix, and explain why it matters most."""


def audit_sequence(sequence_data: dict, target_icp: str) -> str:
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key == "your-key-here":
        print("Error: Set a valid ANTHROPIC_API_KEY in your .env file.")
        return None

    formatted_touches = []
    for t in sequence_data["touches"]:
        formatted_touches.append(f"Touch {t['touch_number']} — {t['label']}:\n{t['content']}")
    formatted_sequence = "\n\n".join(formatted_touches)

    channels_used = ", ".join(sequence_data["channels_used"])
    user_prompt = USER_PROMPT_TEMPLATE.format(
        target_icp=target_icp,
        total_touches=sequence_data["total_touches"],
        channels_used=channels_used,
        formatted_sequence=formatted_sequence,
    )

    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return message.content[0].text
    except anthropic.APIError as e:
        print(f"API error: {e}")
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse and audit an outreach sequence.")
    parser.add_argument("file", help="Path to the sequence text file")
    parser.add_argument("--icp", help="Target ICP description (e.g. 'VP of Sales, Series B SaaS, 50-200 employees')")
    args = parser.parse_args()

    with open(args.file) as f:
        raw_text = f.read()

    result = parse_sequence(raw_text)

    print(f"Total touches: {result['total_touches']}")
    print(f"Channels used: {', '.join(result['channels_used'])}")
    print()
    for t in result["touches"]:
        print(f"  {t['touch_number']}. {t['label']} — {t['word_count']} words")

    if args.icp:
        print("\n=== SEQUENCE AUDIT ===\n")
        audit = audit_sequence(result, args.icp)
        if audit:
            print(audit)
