SYSTEM_PROMPT = (
    "You read plumbing plans. A filled dot marks a joint. "
    "Pipes that cross without a dot are not connected. "
    "A filled bowtie is a closed valve; a hollow bowtie is open. "
    "The source is a labelled tank symbol; fixtures are labelled circles."
)

ANSWER_FORMAT_LINE = (
    "Reply with your reasoning, then a final line in the form "
    "`ANSWER: F2, F5` or `ANSWER: NONE`."
)

FORMAL_QUESTION = (
    "Water enters at SOURCE. Closed valves block flow. Which fixtures receive water? "
    + ANSWER_FORMAT_LINE
)


def formal_question() -> str:
    return FORMAL_QUESTION
