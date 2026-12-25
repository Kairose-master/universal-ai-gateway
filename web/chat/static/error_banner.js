function showChatError(message, reasonCode) {
  const code = typeof reasonCode === "string" && /^[a-zA-Z0-9_-]{1,64}$/.test(reasonCode)
    ? reasonCode
    : "";
  const banner = document.querySelector("#chat-error");
  const action = message && message.indexOf("다시 시도") === -1 ? "잠시 뒤 다시 시도해 주세요." : "";
  banner.textContent = action ? `${code ? `${message} (${code})` : message} ${action}` : (code ? `${message} (${code})` : message);
}

class ChatResponseError extends Error {
  constructor(message, reasonCode) {
    super(message);
    this.reasonCode = reasonCode;
  }
}

function handleChatError(error) {
  if (error instanceof ChatResponseError) {
    showChatError(error.message, error.reasonCode);
  } else {
    showChatError("서버에 연결하지 못했습니다. 다시 시도해 주세요.");
  }
}

async function readChatJSON(response) {
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ChatResponseError("요청을 처리하지 못했습니다.", body?.reason_code);
  }

  let body;
  try {
    body = await response.json();
  } catch {
    throw new ChatResponseError("서버 응답을 읽지 못했습니다.");
  }
  showChatError("");
  return body;
}
