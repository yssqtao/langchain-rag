from typing import (
    TYPE_CHECKING,
    Any,
    Tuple
)
import sys
import logging

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    import tiktoken


class MinxChatOpenAI:

    @staticmethod
    def import_tiktoken() -> Any:
        try:
            import tiktoken
        except ImportError:
            raise ValueError(
                "Could not import tiktoken python package. "
                "This is needed in order to calculate get_token_ids. "
                "Please install it with `pip install tiktoken`."
            )
        return tiktoken

    @staticmethod
    def get_encoding_model(self) -> Tuple[str, "tiktoken.Encoding"]:
        tiktoken_ = MinxChatOpenAI.import_tiktoken()
        if self.tiktoken_model_name is not None:
            model = self.tiktoken_model_name
        else:
            model = self.model_name
        
        # Qwen 系列模型直接使用 cl100k_base 编码，不通过 encoding_for_model
        if model.startswith("qwen"):
            return "cl100k_base", tiktoken_.get_encoding("cl100k_base")
        
        # GPT 模型的特殊处理
        if model == "gpt-3.5-turbo":
            model = "gpt-3.5-turbo-0301"
        elif model == "gpt-4":
            model = "gpt-4-0314"
        
        # Returns the number of tokens used by a list of messages.
        try:
            encoding = tiktoken_.encoding_for_model(model)
        except Exception as e:
            logger.warning(f"Warning: model '{model}' not found. Using cl100k_base encoding.")
            model = "cl100k_base"
            encoding = tiktoken_.get_encoding(model)
        return model, encoding