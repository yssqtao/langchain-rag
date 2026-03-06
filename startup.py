import datetime
import sys
import os
import asyncio
import logging
import uvicorn
from typing import List, Dict
from configs.basic_config import LOG_FORMAT, LOG_PATH
from configs.model_config import LLM_MODELS
from configs.server_config import (FSCHAT_MODEL_WORKERS, FSCHAT_CONTROLLER, FSCHAT_OPENAI_API, HTTPX_DEFAULT_TIMEOUT,
                                   API_SERVER, DEFAULT_BIND_HOST, USE_FASTCHAT)

# 构建多进程
import multiprocessing as mp
from multiprocessing import Process
import argparse

# 获取大模型实例配置
from fastapi import FastAPI
from server.utils import get_model_worker_config, fschat_controller_address, fschat_model_worker_address

logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "-m",
        "--model-worker",
        action="store_true",
        help="run fastchat's model_worker server with specified model name. "
             "specify --model-name if not using default LLM_MODELS",
        dest="model_worker",
    )
    parser.add_argument(
        "-n",
        "--model-name",
        type=str,
        nargs="+",
        default=LLM_MODELS,
        help="specify model name for model worker. "
             "add addition names with space seperated to start multiple model workers.",
        dest="model_name",
    )

    parser.add_argument(
        "-c",
        "--controller",
        type=str,
        help="specify controller address the worker is registered to. default is FSCHAT_CONTROLLER",
        dest="controller_address",
    )

    # 新增：FastChat 模式开关（命令行参数可覆盖配置文件）
    parser.add_argument(
        "--fastchat",
        action="store_true",
        help="启用 FastChat 完整架构（Controller + Model Worker）。默认仅启动 API Server。",
        dest="use_fastchat",
    )
    parser.add_argument(
        "--no-fastchat",
        action="store_true",
        help="禁用 FastChat，仅启动 API Server（直接调用在线 API）。",
        dest="no_fastchat",
    )

    args = parser.parse_args()
    return args, parser


def create_controller_app(
        dispatch_method: str,
        log_level: str = "INFO",
) -> FastAPI:
    import fastchat.constants
    fastchat.constants.LOGDIR = LOG_PATH
    from fastchat.serve.controller import app, Controller, logger
    logger.setLevel(log_level)

    controller = Controller(dispatch_method)
    sys.modules["fastchat.serve.controller"].controller = controller

    app.title = "FastChat Controller"
    app._controller = controller
    return app


def run_controller(log_level: str = "INFO", started_event: mp.Event = None):
    import uvicorn
    import httpx
    from fastapi import Body
    import time
    import sys
    from server.utils import set_httpx_config, get_httpx_client
    set_httpx_config()

    app = create_controller_app(
        dispatch_method=FSCHAT_CONTROLLER.get("dispatch_method"),
        log_level=log_level,
    )
    _set_app_event(app, started_event)

    # add interface to release and load model worker
    @app.post("/release_worker")
    def release_worker(
            model_name: str = Body(..., description="要释放模型的名称", samples=["chatglm-6b"]),
            # worker_address: str = Body(None, description="要释放模型的地址，与名称二选一", samples=[FSCHAT_CONTROLLER_address()]),
            new_model_name: str = Body(None, description="释放后加载该模型"),
            keep_origin: bool = Body(False, description="不释放原模型，加载新模型")
    ) -> Dict:
        available_models = app._controller.list_models()
        if new_model_name in available_models:
            msg = f"要切换的LLM模型 {new_model_name} 已经存在"
            logger.info(msg)
            return {"code": 500, "msg": msg}

        if new_model_name:
            logger.info(f"开始切换LLM模型：从 {model_name} 到 {new_model_name}")
        else:
            logger.info(f"即将停止LLM模型： {model_name}")

        if model_name not in available_models:
            msg = f"the model {model_name} is not available"
            logger.error(msg)
            return {"code": 500, "msg": msg}

        worker_address = app._controller.get_worker_address(model_name)
        if not worker_address:
            msg = f"can not find model_worker address for {model_name}"
            logger.error(msg)
            return {"code": 500, "msg": msg}

        with get_httpx_client() as client:
            r = client.post(worker_address + "/release",
                            json={"new_model_name": new_model_name, "keep_origin": keep_origin})
            if r.status_code != 200:
                msg = f"failed to release model: {model_name}"
                logger.error(msg)
                return {"code": 500, "msg": msg}

        if new_model_name:
            timer = HTTPX_DEFAULT_TIMEOUT  # wait for new model_worker register
            while timer > 0:
                models = app._controller.list_models()
                if new_model_name in models:
                    break
                time.sleep(1)
                timer -= 1
            if timer > 0:
                msg = f"sucess change model from {model_name} to {new_model_name}"
                logger.info(msg)
                return {"code": 200, "msg": msg}
            else:
                msg = f"failed change model from {model_name} to {new_model_name}"
                logger.error(msg)
                return {"code": 500, "msg": msg}
        else:
            msg = f"sucess to release model: {model_name}"
            logger.info(msg)
            return {"code": 200, "msg": msg}

    host = FSCHAT_CONTROLLER["host"]
    port = FSCHAT_CONTROLLER["port"]

    if log_level == "ERROR":
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__

    uvicorn.run(app, host=host, port=port, log_level=log_level.lower())


def run_openai_api(log_level: str = "INFO", started_event: mp.Event = None):
    import uvicorn
    import sys
    from server.utils import set_httpx_config
    set_httpx_config()

    controller_addr = fschat_controller_address()
    app = create_openai_api_app(controller_addr, log_level=log_level)
    _set_app_event(app, started_event)

    host = FSCHAT_OPENAI_API["host"]
    port = FSCHAT_OPENAI_API["port"]
    if log_level == "ERROR":
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__
    uvicorn.run(app, host=host, port=port)


def create_openai_api_app(
        controller_address: str,
        api_keys: List = [],
        log_level: str = "INFO",
) -> FastAPI:
    import fastchat.constants
    fastchat.constants.LOGDIR = LOG_PATH
    from fastchat.serve.openai_api_server import app, CORSMiddleware, app_settings
    from fastchat.utils import build_logger
    logger = build_logger("openai_api", "openai_api.log")
    logger.setLevel(log_level)

    app.add_middleware(
        CORSMiddleware,
        allow_credentials=True,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    sys.modules["fastchat.serve.openai_api_server"].logger = logger
    app_settings.controller_address = controller_address
    app_settings.api_keys = api_keys

    app.title = "FastChat OpeanAI API Server"
    return app


def run_model_worker(
        model_name: str = LLM_MODELS[0],
        controller_address: str = "",
        log_level: str = "INFO",
        q: mp.Queue = None,
        started_event: mp.Event = None,
):
    import uvicorn
    from fastapi import Body
    import sys
    from server.utils import set_httpx_config
    set_httpx_config()

    # TODO 获取本地模型的端口和地址
    kwargs = get_model_worker_config(model_name)
    host = kwargs.pop("host")
    port = kwargs.pop("port")
    kwargs["model_names"] = [model_name]
    kwargs["controller_address"] = controller_address or fschat_controller_address()
    kwargs["worker_address"] = fschat_model_worker_address(model_name)
    model_path = kwargs.get("model_path", "")
    kwargs["model_path"] = model_path

    app = create_model_worker_app(log_level=log_level, **kwargs)
    _set_app_event(app, started_event)
    if log_level == "ERROR":
        sys.stdout = sys.__stdout__
        sys.stderr = sys.__stderr__

    # add interface to release and load model
    @app.post("/release")
    def release_model(
            new_model_name: str = Body(None, description="释放后加载该模型"),
            keep_origin: bool = Body(False, description="不释放原模型，加载新模型")
    ) -> Dict:
        if keep_origin:
            if new_model_name:
                q.put([model_name, "start", new_model_name])
        else:
            if new_model_name:
                q.put([model_name, "replace", new_model_name])
            else:
                q.put([model_name, "stop", None])
        return {"code": 200, "msg": "done"}

    uvicorn.run(app, host=host, port=port, log_level=log_level.lower())


def create_model_worker_app(log_level: str = "INFO", **kwargs) -> FastAPI:
    """
    kwargs包含的字段如下：
    host:
    port:
    model_names:[`model_name`]
    controller_address:
    worker_address:

    """
    import fastchat.constants
    fastchat.constants.LOGDIR = LOG_PATH
    import argparse

    parser = argparse.ArgumentParser()
    args = parser.parse_args([])

    for k, v in kwargs.items():
        setattr(args, k, v)
    if worker_class := kwargs.get("langchain_model"):
        from fastchat.serve.base_model_worker import app
        worker = ""
    # 在线模型API
    elif worker_class := kwargs.get("worker_class"):
        from fastchat.serve.base_model_worker import app

        worker = worker_class(model_names=args.model_names,
                              controller_addr=args.controller_address,
                              worker_addr=args.worker_address)
        sys.modules["fastchat.serve.base_model_worker"].logger.setLevel(log_level)
    # 本地模型
    else:

        from fastchat.serve.model_worker import app, GptqConfig, AWQConfig, ModelWorker, worker_id

        args.gpus = "0"  # GPU的编号,如果有多个GPU，可以设置为"0,1,2,3"
        args.max_gpu_memory = "22GiB"
        args.num_gpus = 1  # model worker的切分是model并行，这里填写显卡的数量

        args.load_8bit = False
        args.cpu_offloading = None

        args.model_names = [""]
        args.conv_template = None
        args.limit_worker_concurrency = 5
        args.stream_interval = 2
        args.no_register = False
        args.embed_in_truncate = False

        for k, v in kwargs.items():
            setattr(args, k, v)
        if args.gpus:
            if args.num_gpus is None:
                args.num_gpus = len(args.gpus.split(','))
            if len(args.gpus.split(",")) < args.num_gpus:
                raise ValueError(
                    f"Larger --num-gpus ({args.num_gpus}) than --gpus {args.gpus}!"
                )
            os.environ["CUDA_VISIBLE_DEVICES"] = args.gpus

        worker = ModelWorker(
            controller_addr=args.controller_address,
            worker_addr=args.worker_address,
            worker_id=worker_id,
            model_path=args.model_path,
            model_names=args.model_names,
            limit_worker_concurrency=args.limit_worker_concurrency,
            no_register=args.no_register,
            device=args.device,
            num_gpus=args.num_gpus,
            max_gpu_memory=args.max_gpu_memory,
            load_8bit=args.load_8bit,
            cpu_offloading=args.cpu_offloading,
            stream_interval=args.stream_interval,
            conv_template=args.conv_template,
            embed_in_truncate=args.embed_in_truncate,
        )
        sys.modules["fastchat.serve.model_worker"].args = args
        sys.modules["fastchat.serve.model_worker"].logger.setLevel(log_level)

    app.title = f"FastChat LLM Server ({args.model_names[0]})"
    app._worker = worker
    return app


def run_api_server(started_event: mp.Event = None, run_mode: str = None):
    from server.api_router import create_app
    import uvicorn

    host = API_SERVER["host"]
    port = API_SERVER["port"]

    # Windows + multiprocessing 场景下，reload 需要 import string 方式启动。
    # 默认关闭，按需通过环境变量开启：API_SERVER_RELOAD=true
    api_reload = os.getenv("API_SERVER_RELOAD", "false").lower() == "true"

    if api_reload:
        if started_event is not None:
            started_event.set()
        uvicorn.run(
            "server.api_router:create_app",
            host=host,
            port=port,
            reload=True,
            reload_dirs=["server", "configs"],
            factory=True,
        )
    else:
        # TODO 实际使用的api server，也就是暴露给前段的接口
        app = create_app()
        _set_app_event(app, started_event)
        uvicorn.run(app, host=host, port=port)



def _set_app_event(app: FastAPI, started_event: mp.Event = None):
    @app.on_event("startup")
    async def on_startup():
        if started_event is not None:
            started_event.set()

# 主进程 start_main_server
def start_main_server():
    import time
    import signal

    # 闭包或工厂函数，返回f 实际的信号处理函数
    def handler(signalname):
        def f(signal_received, frame):
            raise KeyboardInterrupt(f"{signalname} received")

        return f
    
    # 当进程收到信号时，执行handler函数
    signal.signal(signal.SIGINT, handler("SIGINT"))  # 等价于Ctrl+C ，INT=Interrupt
    signal.signal(signal.SIGTERM, handler("SIGTERM")) # 等价于kill或者关机

    args, parser = parse_args()

    # 判断是否启用 FastChat 模式（命令行参数优先于配置文件）
    use_fastchat_mode = USE_FASTCHAT
    if args.use_fastchat:
        use_fastchat_mode = True
    elif args.no_fastchat:
        use_fastchat_mode = False

    if use_fastchat_mode:
        logger.info(f"正在启动服务（FastChat 模式）：")
    else:
        logger.info(f"正在启动服务（轻量模式，仅 API Server）：")

    logger.info(f"如需查看服务日志，请前往 {LOG_PATH}")

    if not use_fastchat_mode:
        logger.info("轻量模式：直接启动 API Server（不加载 FastChat / Worker）")
        run_api_server()
        return

    # https://docs.python.org/zh-cn/3/library/multiprocessing.html#contexts-and-start-methods
    if mp.get_start_method(allow_none=True) is None:
        mp.set_start_method("spawn")  # 确保子进程的创建是安全的

    manager = mp.Manager()
    queue = manager.Queue()
    new_event = manager.Event

    log_level = "INFO"

    # 构建进程初始化信息
    processes = {"online_api": {}, "model_worker": {}}

    # 开始启动控制器
    # 创建一个同步标志，确保主进程在启动其他依赖服务（如 Model Worker）之前
    # 会先等待 Controller 服务完全启动并准备就绪。
    # Event 可以在进程之间共享，用作信号通知
    """
    1.启动 Controller 进程。
    2.等待，直到收到 Controller 已经就绪的明确信号。
    3.Controller 确认就绪后，wait() 不再阻塞，主进程继续执行。
    4.然后，主进程才开始启动 Model Worker 和其他服务。
    """
    controller_started = new_event()
    model_worker_started = []  # 用于等待 Model Worker 就绪

    # ==================== FastChat 组件（仅在 FastChat 模式下启动） ====================
    if use_fastchat_mode:
        # 启动 Controller
        process = Process(
            target=run_controller,
            name=f"controller",
            kwargs=dict(log_level=log_level, started_event=controller_started),
            daemon=True,
        )
        processes["controller"] = process

        # 启动 OpenAI API 网关
        process = Process(
            target=run_openai_api,
            name=f"openai_api",
            daemon=True,
        )
        processes["openai_api"] = process

        # 启动本地模型 Worker
        for model_name in args.model_name:
            config = get_model_worker_config(model_name)
            if not config.get("online_api"):
                e = new_event()
                model_worker_started.append(e)
                process = Process(
                    target=run_model_worker,
                    name=f"model_worker - {model_name}",
                    kwargs=dict(model_name=model_name,
                                controller_address=args.controller_address,
                                log_level=log_level,
                                q=queue,
                                started_event=e),
                    daemon=True,
                )
                processes["model_worker"][model_name] = process

        # 启动在线 API 模型 Worker
        for model_name in args.model_name:
            config = get_model_worker_config(model_name)
            if (config.get("online_api")
                    and config.get("worker_class")
                    and model_name in FSCHAT_MODEL_WORKERS):
                e = new_event()
                model_worker_started.append(e)
                process = Process(
                    target=run_model_worker,
                    name=f"api_worker - {model_name}",
                    kwargs=dict(model_name=model_name,
                                controller_address=args.controller_address,
                                log_level=log_level,
                                q=queue,
                                started_event=e),
                    daemon=True,
                )
                processes["online_api"][model_name] = process


    # 真正使用的api server层，用于适配本地部署的模型或者在线模型
    api_started = new_event()

    process = Process(
        target=run_api_server,
        name=f"API Server",
        kwargs=dict(started_event=api_started),
        daemon=True,
    )

    processes["api"] = process

    def process_count():
        return len(processes) + len(processes["online_api"]) + len(processes["model_worker"]) - 2

    if process_count() == 0:
        parser.print_help()
    else:
        try:
            # ==================== FastChat 模式启动流程 ====================
            if use_fastchat_mode:
                # 等待 Controller 启动
                if p := processes.get("controller"):
                    p.start()
                    p.name = f"{p.name} ({p.pid})"
                    controller_started.wait()

                # 启动 OpenAI API
                if p := processes.get("openai_api"):
                    p.start()
                    p.name = f"{p.name} ({p.pid})"

                # 启动 Model Worker
                for n, p in processes.get("model_worker", {}).items():
                    p.start()
                    p.name = f"{p.name} ({p.pid})"

                for n, p in processes.get("online_api", {}).items():
                    p.start()
                    p.name = f"{p.name} ({p.pid})"

                # 等待所有 Model Worker 就绪
                for e in model_worker_started:
                    e.wait()

            # ==================== 启动 API Server（始终启动） ====================
            if p := processes.get("api"):
                p.start()
                p.name = f"{p.name} ({p.pid})"
                api_started.wait()

            # ==================== 进程管理循环（仅 FastChat 模式需要） ====================
            if use_fastchat_mode:
                while True:
                    cmd = queue.get()
                    e = new_event()
                    if isinstance(cmd, list):
                        model_name, cmd, new_model_name = cmd
                        if cmd == "start":  # 运行新模型
                            logger.info(f"准备启动新模型进程：{new_model_name}")
                            process = Process(
                                target=run_model_worker,
                                name=f"model_worker - {new_model_name}",
                                kwargs=dict(model_name=new_model_name,
                                            controller_address=args.controller_address,
                                            log_level=log_level,
                                            q=queue,
                                            started_event=e),
                                daemon=True,
                            )
                            process.start()
                            process.name = f"{process.name} ({process.pid})"
                            processes["model_worker"][new_model_name] = process
                            e.wait()
                            logger.info(f"成功启动新模型进程：{new_model_name}")
                        elif cmd == "stop":
                            if process := processes["model_worker"].get(model_name):
                                time.sleep(1)
                                process.terminate()
                                process.join()
                                logger.info(f"停止模型进程：{model_name}")
                            else:
                                logger.error(f"未找到模型进程：{model_name}")
                        elif cmd == "replace":
                            if process := processes["model_worker"].pop(model_name, None):
                                logger.info(f"停止模型进程：{model_name}")
                                start_time = datetime.now()
                                time.sleep(1)
                                process.terminate()
                                process.join()
                                process = Process(
                                    target=run_model_worker,
                                    name=f"model_worker - {new_model_name}",
                                    kwargs=dict(model_name=new_model_name,
                                                controller_address=args.controller_address,
                                                log_level=log_level,
                                                q=queue,
                                                started_event=e),
                                    daemon=True,
                                )
                                process.start()
                                process.name = f"{process.name} ({process.pid})"
                                processes["model_worker"][new_model_name] = process
                                e.wait()
                                timing = datetime.now() - start_time
                                logger.info(f"成功启动新模型进程：{new_model_name}。用时：{timing}。")
                            else:
                                logger.error(f"未找到模型进程：{model_name}")
            else:
                # 轻量模式：API Server 启动后保持运行
                logger.info("轻量模式运行中，按 Ctrl+C 停止服务...")
                if p := processes.get("api"):
                    p.join()

        except Exception as e:
            logger.error(e)
            logger.warning("Caught KeyboardInterrupt! Setting stop event...")
        finally:

            for p in processes.values():
                logger.warning("Sending SIGKILL to %s", p)
                # Queues and other inter-process communication primitives can break when
                # process is killed, but we don't care here

                if isinstance(p, dict):
                    for process in p.values():
                        process.kill()
                else:
                    p.kill()

            for p in processes.values():
                logger.info("Process status: %s", p)


if __name__ == '__main__':

    # 运行一个异步事件循环，启动一个主服务器
    # 获取当前线程事件循环，不同Python版本获取方式不同
    if sys.version_info < (3, 10):
        loop = asyncio.get_event_loop()
    else:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # 如果没有，就创建一个新的 loop
            loop = asyncio.new_event_loop()
        # 并且，将新创建的 loop 设置为当前线程的事件循环
        asyncio.set_event_loop(loop)
    # loop 即事件循环，是异步编程的任务调度器
    start_main_server()


    # 在当前的main函数中，获取loop是多余的，因为start_main_server函数不是一个协程函数
    # 其内部的并发是由 mutiprocessing 实现的
"""
注册任务：将多个异步任务（在 asyncio 中称为协程 coroutine）交给事件循环。
运行和调度：事件循环开始运行，它会执行第一个任务。
遇到阻塞就切换：当这个任务遇到一个耗时的 I/O 操作时
    （例如 await some_network_call()），它不会傻等，而是会暂停自己，并把控制权交还给事件循环。
执行其他任务：事件循环拿到控制权后，会立即去执行队列中的下一个任务。
恢复执行：当之前那个耗时的 I/O 操作完成后（比如网络数据返回了），事件循环会收到通知,
    然后在适当的时候唤醒之前暂停的任务，让它从暂停的地方继续执行。
"""
