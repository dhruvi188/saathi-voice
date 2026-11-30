from app.core.errors import NotConfiguredError


class BrowserTTS:
    name = "browser"

    @property
    def configured(self) -> bool:
        return False

    async def synthesize(self, text: str, language: str) -> bytes:
        raise NotConfiguredError("Server voice is off. Replies are read aloud by your browser.")
