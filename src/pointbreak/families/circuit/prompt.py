SYSTEM_PROMPT = (
    "You read circuit schematics. One battery, drawn as two plates, drives the circuit. "
    "A circle with a cross is a lamp. A switch is two small rings joined by a lever: "
    "a lever lying flat between the rings is closed, a lever raised away from one ring is open. "
    "A filled dot marks a junction where wires join. "
    "Wires that cross without a dot, drawn with a small hop, are not connected."
)

ANSWER_FORMAT_LINE = (
    "Reply with your reasoning, then a final line in the form `ANSWER: L2, L5` or `ANSWER: NONE`."
)

FORMAL_QUESTION = (
    "The battery pushes current around the circuit. Wires and closed switches conduct, "
    "open switches do not. A lamp lights when current flows through it, so a lamp that a wire "
    "or closed switch bypasses stays dark. Which lamps light? " + ANSWER_FORMAT_LINE
)


def formal_question() -> str:
    return FORMAL_QUESTION
