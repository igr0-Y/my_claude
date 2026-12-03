from openai import OpenAI
from openai.types.chat import ChatCompletionStreamOptionsParam
from settings import API_KEY, BASE_URL

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL
)

def send_message_stream(model, messages, stats_out):
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        stream=True,
        stream_options=ChatCompletionStreamOptionsParam(include_usage=True),
    )

    for chunk in response:
        if chunk.choices:
            content = chunk.choices[0].delta.content
            if content:
                yield content

        if chunk.usage and stats_out is not None:
            stats_out.update(chunk.usage.model_dump())