from fastapi import Body
from configs import logger, log_verbose, LLM_MODELS, USE_FASTCHAT, ONLINE_LLM_MODEL
from server.utils import BaseResponse, fschat_controller_address, get_httpx_client
from typing import List, Dict


def list_running_models(
        controller_address: str = Body(None, description="Fastchat controller服务器地址",
                                       examples=[fschat_controller_address()]),
):
    '''
    FastChat 模式下从 controller 获取模型列表；
    API-only 模式下直接返回配置中的在线模型。
    '''
    if not USE_FASTCHAT:
        models = [x for x in LLM_MODELS if x]
        if not models:
            models = [
                cfg.get("model_name") or name
                for name, cfg in ONLINE_LLM_MODEL.items()
                if cfg.get("model_name") or name
            ]
        return {"status": 200, "msg": "success", "data": {"models": models}}

    try:
        controller_address = controller_address or fschat_controller_address()
        with get_httpx_client() as client:
            r = client.post(controller_address + "/list_models")
            models = r.json()["models"]
            return {"status": 200, "msg": "success", "data": {"models": models}}
    except Exception as e:
        logger.error(f'{e.__class__.__name__}: {e}',
                     exc_info=e if log_verbose else None)
        return BaseResponse(
            code=500,
            data={},
            msg=f"Failed to get available models from controller: {controller_address}. Error: {e}")
