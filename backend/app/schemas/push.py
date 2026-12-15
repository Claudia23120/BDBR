from pydantic import BaseModel, ConfigDict, Field


class PushConfig(BaseModel):
    # Empty when the server has no VAPID keys: the app then hides the switch
    public_key: str


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=100)


class PushSubscribe(BaseModel):
    model_config = ConfigDict(extra="ignore")

    endpoint: str = Field(min_length=1, max_length=2048)
    keys: PushKeys


class PushUnsubscribe(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2048)
