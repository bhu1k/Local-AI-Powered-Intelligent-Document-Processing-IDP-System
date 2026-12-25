import json
import urllib.request
import urllib.error


OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen2.5:3b"


def generate_json(
    prompt: str,
    model: str = DEFAULT_MODEL
) -> dict:
    """
    Send a prompt to Ollama and return the generated JSON.

    Args:
        prompt: Instructions and document text.
        model: Local Ollama model name.

    Returns:
        Dictionary containing the generated JSON.
    """

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }

    request_data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=request_data,
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=180
        ) as response:

            response_data = json.loads(
                response.read().decode("utf-8")
            )

        generated_text = response_data["response"]

        return json.loads(generated_text)

    except urllib.error.URLError as error:

        raise RuntimeError(
            f"Could not connect to Ollama: {error}"
        ) from error

    except json.JSONDecodeError as error:

        raise ValueError(
            "Ollama did not return valid JSON."
        ) from error

    except KeyError as error:

        raise ValueError(
            "Unexpected response received from Ollama."
        ) from error