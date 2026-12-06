
from ollama import chat
from pydantic import BaseModel


MODEL = "qwen3:4b"


class ResearchResponse(BaseModel):
    hypothesis: str
    evidence: list[str]
    uncertainties: list[str]


def main():
    print("Connecting to Ollama...")

    response = chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a scientific research assistant. "
                    "Never invent evidence. Clearly distinguish "
                    "hypotheses from confirmed facts."
                )
            },
            {
                "role": "user",
                "content": (
                    "Consider the hypothetical rule that entropy "
                    "is constant in an isolated system. Give a possible hypothesis, "
                    "one piece of evidence that would be needed, "
                    "and one uncertainty."
                )
            }
        ],
        format=ResearchResponse.model_json_schema(),
        options={
            "temperature": 0,
            "num_ctx": 4096
        }
    )

    result = ResearchResponse.model_validate_json(
        response.message.content
    )

    print("\n--- AI RESPONSE ---")
    print("Hypothesis:", result.hypothesis)
    print("Evidence:", result.evidence)
    print("Uncertainties:", result.uncertainties)


if __name__ == "__main__":
    main()
