from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import active_session, get_db, get_llm, get_stt, get_tts, rate_limited
from app.api.routes.conversations import require_conversation
from app.locales import DEFAULT_LANGUAGE, LANGUAGE_PATTERN
from app.providers.llm.base import LanguageModel
from app.providers.stt.base import SpeechToText
from app.providers.tts.base import TextToSpeech
from app.schemas import SpeakRequest
from app.services import conversation_service

router = APIRouter()
MAX_AUDIO_BYTES = 25 * 1024 * 1024


@router.get("/status")
def voice_status(
    stt: SpeechToText = Depends(get_stt), llm: LanguageModel = Depends(get_llm), tts: TextToSpeech = Depends(get_tts)
) -> dict:
    return {
        "voice": stt.configured,
        "ai": llm.configured,
        "tts": tts.configured,
        "voice_provider": stt.name,
        "ai_provider": llm.name,
        "tts_provider": tts.name,
    }


@router.post(
    "/speak",
    response_class=Response,
    responses={200: {"content": {"audio/wav": {}}}},
    dependencies=[Depends(rate_limited)],
)
async def speak(
    payload: SpeakRequest, session_id: str = Depends(active_session), tts: TextToSpeech = Depends(get_tts)
) -> Response:
    return Response(content=await tts.synthesize(payload.text, payload.language), media_type="audio/wav")


@router.post("/transcribe", dependencies=[Depends(rate_limited)])
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: str = Form(default=DEFAULT_LANGUAGE, pattern=LANGUAGE_PATTERN),
    conversation_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
    session_id: str = Depends(active_session),
    stt: SpeechToText = Depends(get_stt),
) -> dict:
    wav = await audio.read(MAX_AUDIO_BYTES + 1)
    if not wav:
        raise HTTPException(status_code=400, detail="The recording was empty. Please try again.")
    if len(wav) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="The recording is too large. Please record a shorter message.")
    history = []
    if conversation_id:
        require_conversation(db, conversation_id, session_id)
        history = conversation_service.spoken_turns(conversation_service.load_history(db, conversation_id))
    transcript = await stt.transcribe(wav, language, conversation_id, history)
    return {"text": transcript.text, "detected_language": transcript.detected_language}
