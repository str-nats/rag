<template>
  <div class="chat-page">
    <!-- 侧边栏：知识库选择 -->
    <aside class="chat-sidebar">
      <div class="sidebar-header">
        <h3>知识库</h3>
      </div>
      <div class="kb-list">
        <div
          v-for="kb in knowledgeBases"
          :key="kb.id"
          class="kb-item"
          :class="{ active: selectedKbId === kb.id }"
          @click="selectKb(kb)"
        >
          <el-icon><FolderOpened /></el-icon>
          <span class="kb-name">{{ kb.kb_name }}</span>
          <span class="kb-count">{{ kb.doc_count }}</span>
        </div>
        <div v-if="knowledgeBases.length === 0" class="empty-kb">
          <p>暂无知识库</p>
          <el-button type="primary" link @click="router.push('/knowledge')">
            去创建
          </el-button>
        </div>
      </div>
    </aside>

    <!-- 主聊天区 -->
    <div class="chat-main">
      <!-- 消息列表 -->
      <div class="message-list" ref="messageListRef">
        <!-- 欢迎消息 -->
        <div v-if="messages.length === 0" class="welcome-message fade-in">
          <div class="welcome-icon">
            <svg viewBox="0 0 48 48" fill="none">
              <path d="M24 8L40 16V32L24 40L8 32V16L24 8Z" stroke="url(#chat-logo)" stroke-width="2" fill="none"/>
              <path d="M24 16L32 20V28L24 32L16 28V20L24 16Z" fill="url(#chat-logo)"/>
              <defs>
                <linearGradient id="chat-logo" x1="8" y1="8" x2="40" y2="40">
                  <stop stop-color="#06b6d4"/>
                  <stop offset="1" stop-color="#8b5cf6"/>
                </linearGradient>
              </defs>
            </svg>
          </div>
          <h2>RAG 智能问答</h2>
          <p>选择一个知识库，开始提问</p>
        </div>

        <!-- 消息项 -->
        <div
          v-for="(msg, index) in messages"
          :key="index"
          class="message-item"
          :class="msg.role"
        >
          <!-- 用户消息 -->
          <div v-if="msg.role === 'user'" class="user-message">
            <div class="message-content">{{ msg.content }}</div>
            <div class="message-avatar">
              <div class="avatar user-avatar">
                {{ userStore.user?.nickname?.[0] || 'U' }}
              </div>
            </div>
          </div>

          <!-- AI 消息 -->
          <div v-else class="ai-message">
            <div class="message-avatar">
              <div class="avatar ai-avatar">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 4L20 8V16L12 20L4 16V8L12 4Z" fill="url(#msg-logo)"/>
                  <defs>
                    <linearGradient id="msg-logo" x1="4" y1="4" x2="20" y2="20">
                      <stop stop-color="#06b6d4"/>
                      <stop offset="1" stop-color="#8b5cf6"/>
                    </linearGradient>
                  </defs>
                </svg>
              </div>
            </div>
            <div class="message-content">
              <div class="markdown-body" v-html="renderMarkdown(msg.content)"></div>
              <!-- 来源引用 -->
              <div v-if="msg.sources && msg.sources.length > 0" class="sources">
                <span class="sources-label">参考来源：</span>
                <el-tag v-for="(src, i) in msg.sources" :key="i" size="small" type="info">
                  {{ src.file_name || `文档 ${i + 1}` }}
                </el-tag>
              </div>
            </div>
          </div>
        </div>

        <!-- 加载中 -->
        <div v-if="isLoading" class="message-item ai">
          <div class="ai-message">
            <div class="message-avatar">
              <div class="avatar ai-avatar">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 4L20 8V16L12 20L4 16V8L12 4Z" fill="url(#loading-logo)"/>
                  <defs>
                    <linearGradient id="loading-logo" x1="4" y1="4" x2="20" y2="20">
                      <stop stop-color="#06b6d4"/>
                      <stop offset="1" stop-color="#8b5cf6"/>
                    </linearGradient>
                  </defs>
                </svg>
              </div>
            </div>
            <div class="message-content loading">
              <div class="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区 -->
      <div class="input-area">
        <div class="input-wrapper">
          <el-input
            v-model="inputMessage"
            type="textarea"
            :rows="1"
            :autosize="{ minRows: 1, maxRows: 4 }"
            placeholder="输入你的问题..."
            :disabled="!selectedKbId || isLoading"
            @keydown.enter.exact.prevent="sendMessage"
          />
          <el-button
            type="primary"
            :icon="Promotion"
            :disabled="!selectedKbId || !inputMessage.trim() || isLoading"
            @click="sendMessage"
            class="send-btn"
          />
        </div>
        <p class="input-hint">
          {{ selectedKbId ? '按 Enter 发送' : '请先选择一个知识库' }}
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { Promotion, FolderOpened } from '@element-plus/icons-vue'
import { marked } from 'marked'
import hljs from 'highlight.js'
import 'highlight.js/styles/github-dark.css'
import { getKnowledgeList } from '@/api/knowledge'
import { fetchStream } from '@/utils/stream'
import { saveChatHistory } from '@/api/chat'

const router = useRouter()
const userStore = useUserStore()

const knowledgeBases = ref([])
const selectedKbId = ref(null)
const messages = ref([])
const inputMessage = ref('')
const isLoading = ref(false)
const messageListRef = ref(null)

// 配置 marked
marked.setOptions({
  highlight: function (code, lang) {
    if (lang && hljs.getLanguage(lang)) {
      return hljs.highlight(code, { language: lang }).value
    }
    return hljs.highlightAuto(code).value
  },
  breaks: true,
})

const renderMarkdown = (content) => {
  return marked(content || '')
}

const scrollToBottom = async () => {
  await nextTick()
  if (messageListRef.value) {
    messageListRef.value.scrollTop = messageListRef.value.scrollHeight
  }
}

const fetchKnowledgeBases = async () => {
  try {
    const res = await getKnowledgeList()
    if (res.code === 200) {
      knowledgeBases.value = res.data || []
      if (knowledgeBases.value.length > 0 && !selectedKbId.value) {
        selectKb(knowledgeBases.value[0])
      }
    }
  } catch (error) {
    console.error('获取知识库列表失败:', error)
  }
}

const selectKb = (kb) => {
  selectedKbId.value = kb.id
  messages.value = []
}

const sendMessage = async () => {
  if (!inputMessage.value.trim() || isLoading.value || !selectedKbId.value) return

  const question = inputMessage.value.trim()
  inputMessage.value = ''

  // 添加用户消息
  messages.value.push({
    role: 'user',
    content: question,
  })

  // 添加 AI 消息占位
  const aiMessageIndex = messages.value.length
  messages.value.push({
    role: 'assistant',
    content: '',
    sources: [],
  })

  isLoading.value = true
  await scrollToBottom()

  // 发起流式请求
  fetchStream(
    '/ai/api/ai/chat/stream',
    {
      kb_id: selectedKbId.value,
      question: question,
    },
    // onMessage
    (data) => {
      if (data.type === 'chunk') {
        messages.value[aiMessageIndex].content += data.content
        scrollToBottom()
      } else if (data.type === 'end') {
        isLoading.value = false
        // 保存对话历史
        saveHistory(question, messages.value[aiMessageIndex].content)
      }
    },
    // onError
    (error) => {
      console.error('流式请求失败:', error)
      messages.value[aiMessageIndex].content = '抱歉，请求失败，请重试。'
      isLoading.value = false
    },
    // onComplete
    () => {
      isLoading.value = false
      // 如果 content 不为空，保存历史
      if (messages.value[aiMessageIndex].content && messages.value[aiMessageIndex].content !== '抱歉，请求失败，请重试。') {
        saveHistory(question, messages.value[aiMessageIndex].content)
      }
    }
  )
}

const saveHistory = async (question, answer) => {
  try {
    await saveChatHistory({
      kb: selectedKbId.value,
      question: question,
      answer: answer,
      source_docs: [],
    })
  } catch (error) {
    console.error('保存对话历史失败:', error)
  }
}

onMounted(() => {
  fetchKnowledgeBases()
})
</script>

<style scoped>
.chat-page {
  display: flex;
  height: calc(100vh - 112px);
  margin: -24px;
  background: var(--bg-primary);
}

/* 侧边栏 */
.chat-sidebar {
  width: 280px;
  background: var(--bg-secondary);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  padding: 20px;
  border-bottom: 1px solid var(--border-color);
}

.sidebar-header h3 {
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
}

.kb-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.kb-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all 0.2s ease;
  margin-bottom: 4px;
}

.kb-item:hover {
  background: var(--bg-tertiary);
}

.kb-item.active {
  background: rgba(6, 182, 212, 0.1);
  color: var(--accent-primary);
}

.kb-item .el-icon {
  font-size: 18px;
  flex-shrink: 0;
}

.kb-name {
  flex: 1;
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.kb-count {
  font-size: 12px;
  color: var(--text-muted);
  background: var(--bg-tertiary);
  padding: 2px 8px;
  border-radius: 10px;
}

.empty-kb {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-muted);
}

.empty-kb p {
  margin-bottom: 12px;
}

/* 主聊天区 */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
}

/* 消息列表 */
.message-list {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

/* 欢迎消息 */
.welcome-message {
  text-align: center;
  padding: 80px 20px;
}

.welcome-icon {
  width: 80px;
  height: 80px;
  margin: 0 auto 24px;
}

.welcome-icon svg {
  width: 100%;
  height: 100%;
}

.welcome-message h2 {
  font-family: var(--font-display);
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 8px;
  background: var(--accent-gradient);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.welcome-message p {
  color: var(--text-secondary);
}

/* 消息项 */
.message-item {
  margin-bottom: 24px;
}

.user-message {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.ai-message {
  display: flex;
  gap: 12px;
}

.message-avatar {
  flex-shrink: 0;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 14px;
}

.user-avatar {
  background: var(--accent-gradient);
  color: white;
}

.ai-avatar {
  background: var(--bg-tertiary);
  border: 1px solid var(--border-color);
}

.ai-avatar svg {
  width: 20px;
  height: 20px;
}

.message-content {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: var(--radius-lg);
  line-height: 1.6;
}

.user-message .message-content {
  background: var(--accent-gradient);
  color: white;
  border-bottom-right-radius: 4px;
}

.ai-message .message-content {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-bottom-left-radius: 4px;
}

/* Markdown 样式 */
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3) {
  margin-top: 16px;
  margin-bottom: 8px;
  font-weight: 600;
}

.markdown-body :deep(p) {
  margin-bottom: 8px;
}

.markdown-body :deep(code) {
  background: var(--bg-tertiary);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}

.markdown-body :deep(pre) {
  background: var(--bg-tertiary);
  padding: 16px;
  border-radius: var(--radius-md);
  overflow-x: auto;
  margin-bottom: 12px;
}

.markdown-body :deep(pre code) {
  background: none;
  padding: 0;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 20px;
  margin-bottom: 8px;
}

.markdown-body :deep(li) {
  margin-bottom: 4px;
}

.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--accent-primary);
  padding-left: 12px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

/* 来源引用 */
.sources {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.sources-label {
  font-size: 12px;
  color: var(--text-muted);
}

/* 加载动画 */
.loading {
  padding: 16px 20px !important;
}

.typing-indicator {
  display: flex;
  gap: 4px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: var(--text-muted);
  border-radius: 50%;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 100% {
    opacity: 0.4;
    transform: scale(1);
  }
  50% {
    opacity: 1;
    transform: scale(1.2);
  }
}

/* 输入区 */
.input-area {
  padding: 16px 24px 20px;
  background: var(--bg-secondary);
  border-top: 1px solid var(--border-color);
}

.input-wrapper {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-wrapper :deep(.el-textarea__inner) {
  background: var(--bg-tertiary);
  border-color: var(--border-color);
  border-radius: var(--radius-md);
  padding: 12px 16px;
  color: var(--text-primary);
  resize: none;
}

.input-wrapper :deep(.el-textarea__inner:focus) {
  border-color: var(--accent-primary);
  box-shadow: 0 0 0 2px rgba(6, 182, 212, 0.2);
}

.send-btn {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md);
  flex-shrink: 0;
}

.input-hint {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 8px;
  text-align: center;
}
</style>
