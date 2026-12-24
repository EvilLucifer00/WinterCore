from strands.models.openai import OpenAIModel


class GroqModel(OpenAIModel):
    def format_request(self, *args, **kwargs):
        request = super().format_request(*args, **kwargs)
        # Groq's strict response mode does not use tools or streaming.
        if request.get("response_format", {}).get("type") == "json_schema" and not request["tools"]:
            del request["tools"]
        return request
