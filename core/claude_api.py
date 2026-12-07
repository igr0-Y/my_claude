import json
from openai import OpenAI, Stream
from openai.types.chat import ChatCompletionChunk
from settings import API_KEY, BASE_URL


client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL
)

def send_message_stream(model, messages, stats_out, tools, tool_executor=None):
    current_messages = list(messages)

    for _ in range(5):
        kwargs = {
            "model": model,
            "messages": current_messages,
            "stream": True,
            "stream_options": {"include_usage": True},
            "max_tokens": 16384
        }
        if tools:
            kwargs["tools"] = tools

        response: Stream[ChatCompletionChunk] = client.chat.completions.create(**kwargs)

        tool_calls_map = {}
        turn_text_parts = []

        for chunk in response:
            if chunk.usage and stats_out is not None:
                usage_data = chunk.usage.model_dump()
                stats_out["prompt_tokens"] = stats_out.get("prompt_tokens", 0) + (usage_data.get("prompt_tokens") or 0)
                stats_out["completion_tokens"] = stats_out.get("completion_tokens", 0) + (usage_data.get("completion_tokens") or 0)
                stats_out["cost_rub"] = stats_out.get("cost_rub", 0.0) + (usage_data.get("cost_rub") or 0.0)

            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta

            if delta.content:
                turn_text_parts.append(delta.content)
                yield delta.content

            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in tool_calls_map:
                        tool_calls_map[idx] = {
                            "id": "",
                            "type": "function",
                            "function": {"name": "", "arguments": ""},
                        }
                    if tc.id:
                        tool_calls_map[idx]["id"] += tc.id
                    if tc.function:
                        if tc.function.name:
                            tool_calls_map[idx]["function"]["name"] += tc.function.name
                        if tc.function.arguments:
                            tool_calls_map[idx]["function"]["arguments"] += tc.function.arguments

        if not tool_calls_map or not tool_executor:
            break

        tool_calls_list = [tool_calls_map[i] for i in sorted(tool_calls_map)]
        turn_text = "".join(turn_text_parts)
        if turn_text:
            yield "\n\n"

        current_messages.append({
            "role": "assistant",
            "content": turn_text or None,
            "tool_calls": tool_calls_list,
        })

        for tc in tool_calls_list:
            try:
                args = json.loads(tc["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}

            result = tool_executor(tc["function"]["name"], args)
            current_messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": str(result),
            })


def summarize_messages(model, old_summary, messages_to_compress):
    messages = []

    for message in messages_to_compress:
        messages.append(f"{message['role']}: {message['content']}\n")

    messages = "\n".join(messages)

    prev_summary = old_summary or "Отсутствует"

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": f"Ты сжимаешь историю диалога. Объедини предыдущую сводку и новые сообщения в один компактный, но точный конспект на русском (до 200 слов). Сохрани всё важное: факты о пользователе, его события, предпочтения, договорённости, имена, названия файлов/проектов, принятые решения и суть разговора. Без воды и общих фраз."},
                {"role": "user", "content": f"Предыдущая сводка:\n{prev_summary}\n\nНовые сообщения:\n{messages}"}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Ошибка суммаризации: {e}")
        return None