const state = {
  user: null,
  conversationId: "",
  conversations: [],
  controller: null,
  streaming: false,
}

const el = {
  username: document.querySelector("#username"),
  password: document.querySelector("#password"),
  authState: document.querySelector("#auth-state"),
  authSummary: document.querySelector("#auth-summary"),
  mode: document.querySelector("#mode"),
  modelName: document.querySelector("#model-name"),
  kbName: document.querySelector("#kb-name"),
  conversationName: document.querySelector("#conversation-name"),
  loginBtn: document.querySelector("#login-btn"),
  registerBtn: document.querySelector("#register-btn"),
  refreshBtn: document.querySelector("#refresh-btn"),
  modelsBtn: document.querySelector("#models-btn"),
  newConversationBtn: document.querySelector("#new-conversation-btn"),
  conversationList: document.querySelector("#conversation-list"),
  conversationCount: document.querySelector("#conversation-count"),
  currentUser: document.querySelector("#current-user"),
  currentConversation: document.querySelector("#current-conversation"),
  streamState: document.querySelector("#stream-state"),
  chatLog: document.querySelector("#chat-log"),
  docsPanel: document.querySelector("#docs-panel"),
  metaPanel: document.querySelector("#meta-panel"),
  statusPanel: document.querySelector("#status-panel"),
  composer: document.querySelector("#composer"),
  prompt: document.querySelector("#prompt"),
  sendBtn: document.querySelector("#send-btn"),
  stopBtn: document.querySelector("#stop-btn"),
  clearOutputBtn: document.querySelector("#clear-output-btn"),
  loadMessagesBtn: document.querySelector("#load-messages-btn"),
  requestTip: document.querySelector("#request-tip"),
  modeHint: document.querySelector("#mode-hint"),
  template: document.querySelector("#message-template"),
}

const modeMap = {
  chat: {
    path: "/api/chat",
    label: "通用对话",
    chatType: "general_chat",
    requiresKb: false,
    hint: "当前调用 /api/chat，返回 text + message_id。",
  },
  knowledge_base_chat: {
    path: "/api/chat/knowledge_base_chat",
    label: "知识库问答",
    chatType: "knowledge_base_chat",
    requiresKb: true,
    hint: "当前调用 /api/chat/knowledge_base_chat，需要 knowledge_base_name。",
  },
  search_engine_chat: {
    path: "/api/chat/search_engine_chat",
    label: "联网检索",
    chatType: "real_time_search",
    requiresKb: true,
    hint: "当前调用 /api/chat/search_engine_chat，支持 docs / search 辅助输出。",
  },
  recommend_chat: {
    path: "/api/chat/recommend_chat",
    label: "推荐对话",
    chatType: "recommend_base_chat",
    requiresKb: false,
    hint: "当前调用 /api/chat/recommend_chat，需要会话积累后才可能给出推荐。",
  },
  agent_chat: {
    path: "/api/chat/agent_chat",
    label: "Agent 对话",
    chatType: "agent_chat",
    requiresKb: false,
    hint: "当前调用 /api/chat/agent_chat，会返回工具事件与 final_answer。",
  },
}

const decoder = new TextDecoder()

const setStatus = (text, tone = "info") => {
  el.statusPanel.textContent = text
  el.statusPanel.style.color = tone === "error" ? "#fecaca" : tone === "success" ? "#bbf7d0" : ""
}

const setStreaming = (value) => {
  state.streaming = value
  el.streamState.textContent = value ? "流式传输中" : "空闲"
  el.sendBtn.disabled = value
  el.stopBtn.disabled = !value
}

const setUser = (user) => {
  state.user = user
  el.currentUser.textContent = user ? `${user.username} · ${user.id}` : "未登录"
  el.authState.textContent = user ? "已登录" : "未登录"
  el.authState.classList.toggle("muted", !user)
  el.authSummary.textContent = user ? `当前用户：${user.username}` : "登录后可创建会话、拉取知识库并保存历史。"
}

const setConversation = (id, name = "") => {
  state.conversationId = id || ""
  el.currentConversation.textContent = state.conversationId ? `${name || "已选择会话"} · ${state.conversationId}` : "未选择"
  renderConversations()
}

const getMode = () => modeMap[el.mode.value]

const createMessage = (role, text = "", tone = "") => {
  const node = el.template.content.firstElementChild.cloneNode(true)
  node.classList.add(role)
  if (tone) node.classList.add(tone)
  node.querySelector(".message-role").textContent = role
  node.querySelector(".message-body").textContent = text
  el.chatLog.append(node)
  el.chatLog.scrollTop = el.chatLog.scrollHeight
  return node.querySelector(".message-body")
}

const appendItem = (target, title, body) => {
  const empty = target.classList.contains("empty-state")
  if (empty) target.textContent = ""
  target.classList.remove("empty-state")
  const item = document.createElement("div")
  item.className = "item-card"
  const strong = document.createElement("strong")
  strong.textContent = title
  const content = document.createElement("div")
  content.textContent = body
  item.append(strong, content)
  target.append(item)
}

const resetAuxPanels = () => {
  el.docsPanel.textContent = "暂无文档引用"
  el.docsPanel.className = "aux-panel empty-state"
  el.metaPanel.textContent = "暂无辅助输出"
  el.metaPanel.className = "aux-panel empty-state"
}

const renderConversations = () => {
  el.conversationCount.textContent = String(state.conversations.length)
  if (state.conversations.length === 0) {
    el.conversationList.textContent = "暂无会话"
    el.conversationList.className = "conversation-list empty-state"
    return
  }

  el.conversationList.className = "conversation-list"
  el.conversationList.textContent = ""
  state.conversations.forEach((item) => {
    const btn = document.createElement("button")
    btn.type = "button"
    btn.className = "conversation-item"
    if (item.id === state.conversationId) btn.classList.add("active")
    btn.innerHTML = `<div>${item.name || "未命名会话"}</div><small>${item.chat_type || "unknown"} · ${item.create_time || ""}</small>`
    btn.addEventListener("click", () => {
      setConversation(item.id, item.name)
      loadMessages()
    })
    el.conversationList.append(btn)
  })
}

const request = async (path, options = {}) => {
  const response = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  })

  const text = await response.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = text
  }

  if (!response.ok) {
    const detail = typeof data === "object" && data ? data.detail || data.msg || JSON.stringify(data) : text
    throw new Error(detail || `请求失败: ${response.status}`)
  }

  if (typeof data === "object" && data?.status === 401) throw new Error(data.message || "认证失败")
  return data
}

const ensureAuth = () => {
  if (state.user) return true
  setStatus("请先登录或注册后再继续。", "error")
  return false
}

const ensureConversation = async () => {
  if (state.conversationId) return state.conversationId
  const mode = getMode()
  const needCreate = mode.label !== "通用对话" || !!state.user
  if (!needCreate) return ""
  await createConversation()
  return state.conversationId
}

const login = async () => {
  const username = el.username.value.trim()
  const password = el.password.value.trim()
  if (!username || !password) {
    setStatus("请输入用户名和密码。", "error")
    return
  }

  const data = await request("/api/users/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  })

  setUser({ id: data.id, username: data.username })
  setStatus("登录成功。", "success")
  await refreshConversations()
}

const register = async () => {
  const username = el.username.value.trim()
  const password = el.password.value.trim()
  if (!username || !password) {
    setStatus("请输入用户名和密码。", "error")
    return
  }

  const data = await request("/api/users/register", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  })

  setUser({ id: data.id, username: data.username })
  setStatus("注册成功，已同步登录态。", "success")
  await refreshConversations()
}

const createConversation = async () => {
  if (!ensureAuth()) return
  const mode = getMode()
  const data = await request("/api/conversations", {
    method: "POST",
    body: JSON.stringify({
      user_id: state.user.id,
      name: el.conversationName.value.trim() || "new_chat",
      chat_type: mode.chatType,
    }),
  })

  setConversation(data.id, el.conversationName.value.trim() || "new_chat")
  setStatus(`已创建会话 ${data.id}。`, "success")
  await refreshConversations()
}

const refreshConversations = async () => {
  if (!state.user) {
    state.conversations = []
    renderConversations()
    return
  }

  const mode = getMode()
  const data = await request(`/api/users/${state.user.id}/conversations?chat_types=${encodeURIComponent(mode.chatType)}`)
  state.conversations = data.data || []
  if (state.conversationId && !state.conversations.some((item) => item.id === state.conversationId)) {
    setConversation("", "")
  }
  renderConversations()
}

const loadMessages = async () => {
  if (!state.conversationId) {
    setStatus("请先选择或创建会话。", "error")
    return
  }

  const mode = getMode()
  const data = await request(`/api/conversations/${state.conversationId}/messages?chat_types=${encodeURIComponent(mode.chatType)}`)
  el.chatLog.textContent = ""
  ;(data.data || []).forEach((item) => {
    createMessage("user", item.query || "")
    createMessage("assistant", item.response || "")
  })
  setStatus("已加载会话历史。", "success")
}

const loadModels = async () => {
  const data = await request("/api/llm_model/list_running_models", {
    method: "GET",
  })

  el.metaPanel.textContent = ""
  el.metaPanel.className = "aux-panel"
  const models = data?.data?.models || []
  if (models.length === 0) {
    el.metaPanel.textContent = "当前没有返回运行中模型，可能 FastChat 未启用。"
    return
  }

  models.forEach((name) => appendItem(el.metaPanel, "运行中模型", name))
  setStatus("已获取运行中模型。", "success")
}

const parseSseChunk = (buffer, onEvent) => {
  const parts = buffer.split(/\n\n/)
  const rest = parts.pop() || ""

  parts.forEach((part) => {
    const lines = part.split(/\n/)
    const payload = lines
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trim())
      .join("\n")

    if (!payload) return

    try {
      onEvent(JSON.parse(payload))
    } catch {
      appendItem(el.metaPanel, "原始流片段", payload)
    }
  })

  return rest
}

const handleStreamEvent = (mode, event, answerBody) => {
  if (event.text) answerBody.textContent += event.text
  if (event.answer) answerBody.textContent += event.answer
  if (event.final_answer) {
    answerBody.textContent += `\n\n${event.final_answer}`
    appendItem(el.metaPanel, "Agent Final", event.final_answer)
  }
  if (event.message_id) appendItem(el.metaPanel, "message_id", event.message_id)
  if (event.docs) {
    const docs = Array.isArray(event.docs) ? event.docs : [String(event.docs)]
    docs.forEach((item, index) => appendItem(el.docsPanel, `文档 ${index + 1}`, item))
  }
  if (event.search) {
    const items = Array.isArray(event.search) ? event.search : [String(event.search)]
    items.forEach((item, index) => appendItem(el.metaPanel, `检索 ${index + 1}`, item))
  }
  if (event.tools) {
    const items = Array.isArray(event.tools) ? event.tools : [String(event.tools)]
    items.forEach((item, index) => appendItem(el.metaPanel, `工具事件 ${index + 1}`, item))
  }
  if (event["recommend course"]) {
    const items = Array.isArray(event["recommend course"]) ? event["recommend course"] : [String(event["recommend course"])]
    items.forEach((item, index) => appendItem(el.metaPanel, `推荐 ${index + 1}`, item))
  }
  if (mode.key === "agent_chat" && !event.tools && !event.final_answer && event.answer) {
    appendItem(el.metaPanel, "Agent Token", event.answer)
  }
}

const streamPost = async (url, payload, mode) => {
  state.controller = new AbortController()
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: state.controller.signal,
  })

  if (!response.ok || !response.body) {
    const text = await response.text()
    throw new Error(text || `请求失败: ${response.status}`)
  }

  const userBody = createMessage("user", payload.query)
  const answerBody = createMessage("assistant", "")
  let buffer = ""
  const reader = response.body.getReader()

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    buffer = parseSseChunk(buffer, (event) => handleStreamEvent(mode, event, answerBody))
    el.chatLog.scrollTop = el.chatLog.scrollHeight
  }

  const tail = decoder.decode()
  if (tail) buffer += tail
  if (buffer.trim()) parseSseChunk(`${buffer}\n\n`, (event) => handleStreamEvent(mode, event, answerBody))
}

const send = async (event) => {
  event.preventDefault()
  const query = el.prompt.value.trim()
  const mode = getMode()

  if (!query) {
    setStatus("请输入问题内容。", "error")
    return
  }

  if (mode.requiresKb && !el.kbName.value.trim()) {
    setStatus("当前模式需要填写知识库名。", "error")
    return
  }

  if (!ensureAuth()) return
  const conversationId = await ensureConversation()

  resetAuxPanels()
  setStreaming(true)
  setStatus(`正在调用 ${mode.path} ...`)

  const payload = {
    query,
    conversation_id: conversationId,
    model_name: el.modelName.value.trim() || "qwen-plus",
    prompt_name: mode.chatType,
  }

  if (mode.key === "knowledge_base_chat") payload.knowledge_base_name = el.kbName.value.trim()
  if (mode.key === "search_engine_chat") {
    payload.knowledge_base_name = el.kbName.value.trim()
    payload.search_top_k = 3
    payload.retrival_top_k = 3
  }

  try {
    await streamPost(mode.path, payload, { ...mode, key: el.mode.value })
    el.prompt.value = ""
    setStatus("流式响应完成。", "success")
    await refreshConversations()
  } catch (error) {
    createMessage("system", error.message || String(error), "error")
    setStatus(error.message || "请求失败。", "error")
  } finally {
    setStreaming(false)
    state.controller = null
  }
}

const stop = () => {
  if (!state.controller) return
  state.controller.abort()
  setStreaming(false)
  setStatus("已中止当前请求。")
}

const clearOutput = () => {
  el.chatLog.textContent = ""
  resetAuxPanels()
  setStatus("输出已清空。")
}

const updateModeUi = () => {
  const mode = getMode()
  el.modeHint.textContent = mode.hint
  el.requestTip.textContent = mode.requiresKb ? "当前模式会校验 knowledge_base_name。" : "当前模式不强制要求知识库名。"
  refreshConversations().catch((error) => setStatus(error.message, "error"))
}

el.loginBtn.addEventListener("click", () => login().catch((error) => setStatus(error.message, "error")))
el.registerBtn.addEventListener("click", () => register().catch((error) => setStatus(error.message, "error")))
el.refreshBtn.addEventListener("click", () => refreshConversations().catch((error) => setStatus(error.message, "error")))
el.modelsBtn.addEventListener("click", () => loadModels().catch((error) => setStatus(error.message, "error")))
el.newConversationBtn.addEventListener("click", () => createConversation().catch((error) => setStatus(error.message, "error")))
el.loadMessagesBtn.addEventListener("click", () => loadMessages().catch((error) => setStatus(error.message, "error")))
el.clearOutputBtn.addEventListener("click", clearOutput)
el.stopBtn.addEventListener("click", stop)
el.mode.addEventListener("change", updateModeUi)
el.composer.addEventListener("submit", send)

setUser(null)
setConversation("", "")
setStreaming(false)
resetAuxPanels()
updateModeUi()
setStatus("前端已就绪。请先登录，然后创建会话并开始对话。")
