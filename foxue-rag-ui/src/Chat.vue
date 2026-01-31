<template>
  <div class="chat-wrapper">
    <!-- ===== 左侧会话侧边栏 ===== -->
    <div class="sidebar">
      <div class="sidebar-header">📖 会话列表</div>
      <div class="sessions-list">
        <div
          v-for="s in sessions"
          :key="s.session_id"
          :class="{ active: currentSession && currentSession.session_id === s.session_id }"
          @click="selectSession(s)"
        >
          {{ s.title || '会话 ' + s.session_id }}
     <!-- 编辑按钮 -->
        <button class="edit-btn" @click="editSessionName(s)">✏️</button>

        <!-- 删除按钮 -->
        <button class="delete-btn" @click="deleteSession(s.session_id)">🗑️</button>
        </div>
      </div>
      <button class="new-session-btn" @click="newSession">+ 新建会话</button>

    </div>

    <!-- ===== 主体聊天区域 ===== -->
    <div class="chat-main">
      <div class="chat-header">
        <h2 class="title">📖 佛学 RAG 问答</h2>
        <button class="logout-btn" @click="logout">退出登录</button>
      </div>

      <div class="chat-box" ref="chatBox">
        <div
          v-for="(msg, index) in messages"
          :key="index"
          :class="['message', msg.role]"
        >
          <div class="bubble">
            <div v-if="msg.role === 'assistant'">
              <div class="answer-text">{{ msg.content }}</div>
              <div v-if="msg.references && msg.references.length" class="refs">
                <div class="refs-title">📚 参考原文</div>
                <div
                  v-for="ref in msg.references"
                  :key="ref.ref"
                  class="ref-item"
                  @click="openRef(ref)"
                >
                  资料 {{ ref.ref }}
                </div>
              </div>
            </div>
            <div v-else class="user-message">
              <div v-if="editingMessageId !== msg.id">
                <span>{{ msg.content }}</span>
                <button class="msg-edit-btn" @click="startEdit(msg)">✏️</button>
              </div>

              <div v-else class="edit-area">
                <textarea v-model="editContent"></textarea>
                <div class="edit-actions">
                  <button class="cancel-btn" @click="cancelEdit">取消</button>
                  <button class="save-btn" @click="saveEdit(msg)">保存并重新生成</button>
                </div>
              </div>
            </div>

          </div>
        </div>

        <div v-if="loading" class="message assistant">
          <div class="bubble loading">正在思考中……</div>
        </div>
      </div>

      <div class="input-box">
        <input
          v-model="input"
          @keyup.enter="send"
          placeholder="请输入你的问题，例如：如何修行止观？"
          :disabled="loading"
        />
        <button @click="send" :disabled="loading || !input.trim()">发送</button>
      </div>
    </div>

    <!-- ===== 参考资料弹窗 ===== -->
    <transition name="slide-up">
      <div v-if="refPanel.visible" class="ref-panel">
        <div class="ref-header">
          <span>📄 资料 {{ refPanel.ref }}</span>
          <button class="close-btn" @click="refPanel.visible = false">✕</button>
        </div>
        <div class="ref-content">{{ refPanel.content }}</div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted } from "vue";
import { useRouter } from "vue-router";

const input = ref("");
const loading = ref(false);
const chatBox = ref(null);

// 多会话相关
const sessions = ref([]);
const currentSession = ref(null);
const messages = ref([]);

//编辑状态
const editingMessageId = ref(null);
const editContent = ref("");

//编辑控制
function startEdit(msg) {
  console.log("编辑消息ID:", msg.id);
  editingMessageId.value = msg.id;
  console.log(editingMessageId.value);
  editContent.value = msg.content;
}

function cancelEdit() {
  editingMessageId.value = null;
  editContent.value = "";
}

async function saveEdit(msg) {
  const newText = editContent.value.trim();
  if (!newText) return;

  const token = localStorage.getItem("token");

  try {
    loading.value = true;

    const res = await fetch(
      `http://192.168.88.151:8000/messages/${msg.id}/edit`,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({
          new_content: newText
        })
      }
    );

    if (!res.ok) throw new Error("编辑失败");

    // ★ 关键：不要手动改 messages
    // 重新拉取整个会话，保证一致性
    await loadMessages(currentSession.value.session_id);

    editingMessageId.value = null;
    editContent.value = "";
  } catch (err) {
    console.error(err);
    alert("编辑并重新生成失败");
  } finally {
    loading.value = false;
  }
}

// ref 弹窗
const refPanel = ref({
  visible: false,
  ref: 0,
  content: ""
});
// 弹窗修改会话名称
async function editSessionName(session) {
  const newName = prompt("请输入新的会话名称", session.title || '');
  if (!newName || newName.trim() === "") return;

  const token = localStorage.getItem("token");
  try {
    const res = await fetch(`http://192.168.88.151:8000/sessions/${session.session_id}`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: JSON.stringify({ title: newName.trim() })
    });

    if (!res.ok) throw new Error("修改失败");

    // 更新前端会话列表
    session.title = newName.trim();
  } catch (err) {
    console.error(err);
    alert("修改会话名称失败");
  }
}
// 删除会话
async function deleteSession(session_id) {
  const token = localStorage.getItem("token");
  try {
    const res = await fetch(`http://192.168.88.151:8000/sessions/${session_id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` }
    });
    if (!res.ok) throw new Error("删除失败");
    // 前端更新会话列表
    sessions.value = sessions.value.filter(s => s.session_id !== session_id);
    if (currentSession.value?.session_id === session_id) {
      currentSession.value = sessions.value[0] || null;
      messages.value = [];
      if (currentSession.value) await loadMessages(currentSession.value.session_id);
    }
  } catch (err) {
    console.error(err);
    alert("删除会话失败");
  }
}

const router = useRouter();

// ====== 登录状态检查 + 初始化会话 ======
onMounted(async () => {
  const token = localStorage.getItem("token");
  if (!token) {
    router.push("/login");
    return;
  }

  try {
    // 1️⃣ 拉取会话列表
    const res = await fetch("http://192.168.88.151:8000/sessions", {
      headers: { "Authorization": `Bearer ${token}` }
    });
    if (!res.ok) throw new Error("获取会话列表失败");
    sessions.value = await res.json();

    if (sessions.value.length > 0) {
      // 2️⃣ 默认加载第一个会话
      currentSession.value = sessions.value[0];
      await loadMessages(currentSession.value.session_id);
    } else {
      // 如果没有会话，创建一个空消息
      messages.value = [
        { role: "assistant", content: "你好，我是佛学 RAG 助手，可以向我提问经典或修行问题。" }
      ];
    }
  } catch (err) {
    console.error(err);
  }
});

// ====== 加载指定会话消息 ======
async function loadMessages(session_id) {
  const token = localStorage.getItem("token");
  try {
    const res = await fetch(`http://192.168.88.151:8000/messages?session_id=${session_id}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    if (!res.ok) throw new Error("获取消息失败");

    const data = await res.json();

    messages.value = data.map(msg => ({
      id: msg.id,
      role: msg.role,
      content: msg.content,
      references: msg.references || []
    }));
    await scrollToBottom();
  } catch (err) {
    console.error(err);
  }
}

// ====== 切换会话 ======
async function selectSession(session) {
  currentSession.value = session;
  await loadMessages(session.session_id);
}

// ====== 新建会话 ======
async function newSession() {
  const token = localStorage.getItem("token");
  try {
    const res = await fetch("http://192.168.88.151:8000/sessions", {
      method: "POST",
      headers: { "Authorization": `Bearer ${token}` }
    });
    if (!res.ok) throw new Error("新建会话失败");
    const newSessionData = await res.json();
    sessions.value.push(newSessionData);
    currentSession.value = newSessionData;
    messages.value = [
      { role: "assistant", content: "你好，我是佛学 RAG 助手，可以向我提问经典或修行问题。" }
    ];
  } catch (err) {
    console.error(err);
  }
}

// ====== 登出 ======
function logout() {
  localStorage.removeItem("token");
  messages.value = [
    { role: "assistant", content: "你好，我是佛学 RAG 助手，可以向我提问经典或修行问题。" }
  ];
  router.push("/login");
}

// ====== 打开参考资料弹窗 ======
function openRef(ref) {
  refPanel.value.ref = ref.ref;
  refPanel.value.content = ref.content;
  refPanel.value.visible = true;
}

// ====== 发送消息 ======
async function send() {
  const text = input.value.trim();
  if (!text || loading.value || !currentSession.value) return;

  messages.value.push({ role: "user", content: text });
  input.value = "";
  loading.value = true;
  await scrollToBottom();

  try {
    const token = localStorage.getItem("token");
    if (!token) throw new Error("未登录");

    const res = await fetch("http://192.168.88.151:8000/rag", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
      },
      body: JSON.stringify({
        query: text,
        session_id: currentSession.value.session_id
      })
    });

    if (!res.ok) throw new Error("后端请求失败");

    const data = await res.json();
    console.log(data);

    // 获取到后端返回的用户消息 ID 和 AI 回复消息 ID
    const userMessageId = data.user_message_id; // 用户消息 ID
    const assistantMessageId = data.assistant_message_id; // AI 回复消息 ID

    // 将新消息添加到 messages 中，并分别设置它们的 message_id
    const newUserMessage = {
      role: "user",
      content: text,
      id: userMessageId // 使用用户消息的 message_id
    };

    const newAssistantMessage = {
      role: "assistant",
      content: data.answer || "（后端未返回答案）",
      references: data.references || [],
      id: assistantMessageId // 使用 AI 回复消息的 message_id
    };

    messages.value.push(newUserMessage);  // 将用户消息加入消息列表
    messages.value.push(newAssistantMessage);  // 将 AI 回复消息加入消息列表

  } catch (err) {
    console.error(err);
    messages.value.push({
      role: "assistant",
      content: "发生错误，请检查后端是否正常运行。"
    });
  } finally {
    loading.value = false;
    await scrollToBottom();
  }
}


// ====== 滚动到底部 ======
async function scrollToBottom() {
  await nextTick();
  if (chatBox.value) {
    chatBox.value.scrollTop = chatBox.value.scrollHeight;
  }
}

</script>

<style scoped>
/* --- 聊天整体 --- */
.chat-wrapper {
  display: flex;
  height: 90vh;
  max-width: 1200px;
  margin: 40px auto;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 6px 18px rgba(0,0,0,0.12);
  background: #f9fafb;
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
}

/* ===== 左侧侧边栏 ===== */
/* --- 聊天整体 --- */
.chat-wrapper {
  display: flex;
  height: 90vh;
  max-width: 1200px;
  margin: 40px auto;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 6px 18px rgba(0,0,0,0.12);
  background: #f9fafb;
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
  min-width: 900px; /* 确保总宽度至少为 900px */
}

/* ===== 左侧侧边栏 ===== */
.sidebar {
  width: 250px;  /* 侧边栏固定宽度 */
  background: #ffffff;
  border-right: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  font-weight: bold;
  font-size: 16px;
  padding: 16px;
  border-bottom: 1px solid #e5e7eb;
  background: #f3f4f6;
}

.sessions-list {
  flex: 1;
  overflow-y: auto;
}

.sessions-list div {
  padding: 12px 16px;
  cursor: pointer;
  border-radius: 8px;
  margin: 4px 8px;
  transition: all 0.2s;
}

.sessions-list div.active {
  background-color: #4f46e5;
  color: #fff;
}

.sessions-list div:hover {
  background-color: #e0e7ff;
}

.new-session-btn {
  margin: 8px;
  padding: 10px;
  border: none;
  background-color: #4f46e5;
  color: #fff;
  border-radius: 8px;
  cursor: pointer;
  font-weight: bold;
  transition: background 0.2s;
}

.new-session-btn:hover {
  background-color: #6366f1;
}

/* ===== 主聊天区 ===== */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 600px; /* 聊天区最小宽度 */
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: #f3f4f6;
  border-bottom: 1px solid #e5e7eb;
}

.title {
  font-size: 20px;
  font-weight: bold;
  color: #111;
}

.logout-btn {
  background: transparent;
  border: 1px solid #e5e7eb;
  padding: 6px 14px;
  border-radius: 16px;
  cursor: pointer;
  font-size: 14px;
  color: #374151;
  transition: all 0.2s;
}

.logout-btn:hover {
  background: #f3f4f6;
  color: #111;
}

.chat-box {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
  background: #f9fafb;
}

.message {
  display: flex;
  margin-bottom: 12px;
}

.message.user {
  justify-content: flex-end;
}

.message.assistant {
  justify-content: flex-start;
}

.bubble {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 16px;
  white-space: pre-wrap;
  word-break: break-word;
  box-shadow: 0 2px 6px rgba(0,0,0,0.05);
}

.message.user .bubble {
  background: linear-gradient(120deg, #4f46e5, #6366f1);
  color: white;
  border-bottom-right-radius: 2px;
}

.message.assistant .bubble {
  background: #ffffff;
  color: #111;
  border-bottom-left-radius: 2px;
}

/* 输入框 */
.input-box {
  display: flex;
  gap: 10px;
  padding: 12px 16px;
  border-top: 1px solid #e5e7eb;
  background: #f3f4f6;
}

.input-box input {
  flex: 1;
  padding: 12px 16px;
  border-radius: 24px;
  border: 1px solid #ccc;
  outline: none;
  font-size: 16px;
}

.input-box input:focus {
  border-color: #4f46e5;
  box-shadow: 0 0 8px rgba(79,70,229,0.2);
}

.input-box button {
  padding: 0 24px;
  font-size: 16px;
  border-radius: 24px;
  border: none;
  background: #4f46e5;
  color: white;
  cursor: pointer;
}

.input-box button:hover {
  background: #6366f1;
}

/* 参考资料弹窗 */
.ref-panel {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  max-width: 700px;
  max-height: 300px;
  overflow-y: auto;
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 4px 15px rgba(0,0,0,0.2);
  padding: 16px;
  z-index: 100;
  animation: fadeIn 0.2s;
}

.ref-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
  margin-bottom: 8px;
}

.close-btn {
  cursor: pointer;
  border: none;
  background: transparent;
  font-size: 18px;
  color: #888;
}

.close-btn:hover {
  color: #333;
}

.ref-content {
  line-height: 1.5;
  white-space: pre-wrap;
}

/* 弹窗动画 */
.slide-up-enter-active,
.slide-up-leave-active {
  transition: all 0.3s ease;
}
.slide-up-enter-from,
.slide-up-leave-to {
  opacity: 0;
  transform: translateY(20px);
}

/* 会话标题 */
.session-title {
  cursor: pointer;
  margin-right: 8px;
}

/* 编辑按钮样式 */
.edit-btn {
  background: #facc15; /* 黄色背景 */
  color: white;
  border: none;
  border-radius: 50%;
  width: 24px;
  height: 24px;
  font-size: 14px;
  cursor: pointer;
  margin-right: 4px;
  transition: background 0.2s;
}

.edit-btn:hover {
  background: #eab308; /* 悬停加深 */
}

/* 删除按钮 */
.delete-btn {
  background: #f44336; /* 红色背景 */
  color: white;
  border: none;
  border-radius: 50%;
  width: 24px;
  height: 24px;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.2s;
}

.delete-btn:hover {
  background: #d32f2f; /* 悬停加深 */
}
/* 用户消息编辑按钮 */
.msg-edit-btn {
  margin-left: 8px;
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 14px;
  color: #eab308;
}

.msg-edit-btn:hover {
  color: #ca8a04;
}

/* 编辑区 */
.edit-area textarea {
  width: 100%;
  min-height: 80px;
  border-radius: 8px;
  padding: 8px;
  border: 1px solid #ccc;
  font-size: 14px;
}

.edit-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 6px;
}

.cancel-btn {
  background: #e5e7eb;
  border: none;
  padding: 6px 12px;
  border-radius: 6px;
  cursor: pointer;
}

.save-btn {
  background: #4f46e5;
  color: white;
  border: none;
  padding: 6px 12px;
  border-radius: 6px;
  cursor: pointer;
}

.save-btn:hover {
  background: #6366f1;
}

</style>
