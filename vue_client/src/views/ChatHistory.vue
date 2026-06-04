<template>
  <div class="chat-history">
    <!-- 头部 -->
    <div class="header fade-in">
      <h2 class="page-title">对话历史</h2>
      <el-input
        v-model="searchQuery"
        placeholder="搜索对话..."
        :prefix-icon="Search"
        clearable
        class="search-input"
      />
    </div>

    <!-- 历史列表 -->
    <div class="history-list">
      <div
        v-for="(item, index) in filteredHistory"
        :key="item.id"
        class="history-item"
        :style="{ animationDelay: `${index * 0.05}s` }"
        @click="viewDetail(item)"
      >
        <div class="item-header">
          <div class="item-kb">
            <el-icon><FolderOpened /></el-icon>
            <span>{{ item.kb_name || '未知知识库' }}</span>
          </div>
          <span class="item-time">{{ formatDateTime(item.created_at) }}</span>
        </div>

        <div class="item-question">
          <el-icon><ChatDotRound /></el-icon>
          <span>{{ item.question }}</span>
        </div>

        <div class="item-answer">
          <span class="answer-preview">{{ item.answer?.substring(0, 100) }}...</span>
        </div>

        <div class="item-footer">
          <el-button type="primary" link @click.stop="viewDetail(item)">
            查看详情
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="filteredHistory.length === 0 && !loading" class="empty-state">
        <el-icon :size="64"><ChatDotRound /></el-icon>
        <h3>暂无对话记录</h3>
        <p>开始提问，记录将显示在这里</p>
        <el-button type="primary" @click="router.push('/chat')">
          开始问答
        </el-button>
      </div>
    </div>

    <!-- 详情对话框 -->
    <el-dialog v-model="detailVisible" title="对话详情" width="700px">
      <div v-if="currentItem" class="detail-content">
        <div class="detail-section">
          <h4>问题</h4>
          <div class="detail-question">{{ currentItem.question }}</div>
        </div>
        <div class="detail-section">
          <h4>回答</h4>
          <div class="markdown-body" v-html="renderMarkdown(currentItem.answer)"></div>
        </div>
        <div v-if="currentItem.source_docs" class="detail-section">
          <h4>参考来源</h4>
          <div class="detail-sources">
            <el-tag
              v-for="(src, i) in parseSources(currentItem.source_docs)"
              :key="i"
              type="info"
            >
              {{ src.file_name || `文档 ${i + 1}` }}
            </el-tag>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, FolderOpened, ChatDotRound, ArrowRight } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { getChatHistory } from '@/api/chat'

const router = useRouter()
const searchQuery = ref('')
const history = ref([])
const loading = ref(false)
const detailVisible = ref(false)
const currentItem = ref(null)

const filteredHistory = computed(() => {
  if (!searchQuery.value) return history.value
  const query = searchQuery.value.toLowerCase()
  return history.value.filter(
    (item) =>
      item.question.toLowerCase().includes(query) ||
      (item.answer && item.answer.toLowerCase().includes(query))
  )
})

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('zh-CN')
}

const renderMarkdown = (content) => {
  return marked(content || '')
}

const parseSources = (sourceDocs) => {
  if (!sourceDocs) return []
  try {
    return typeof sourceDocs === 'string' ? JSON.parse(sourceDocs) : sourceDocs
  } catch {
    return []
  }
}

const fetchHistory = async () => {
  loading.value = true
  try {
    const res = await getChatHistory()
    if (res.code === 200) {
      history.value = res.data || []
    }
  } catch (error) {
    ElMessage.error('获取对话历史失败')
  } finally {
    loading.value = false
  }
}

const viewDetail = (item) => {
  currentItem.value = item
  detailVisible.value = true
}

onMounted(() => {
  fetchHistory()
})
</script>

<style scoped>
.chat-history {
  max-width: 900px;
  margin: 0 auto;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title {
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 600;
}

.search-input {
  width: 300px;
}

/* 历史列表 */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.history-item {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s ease;
  animation: fadeIn 0.5s ease-out backwards;
}

.history-item:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
  border-color: var(--accent-primary);
}

.item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.item-kb {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--accent-primary);
}

.item-time {
  font-size: 13px;
  color: var(--text-muted);
}

.item-question {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 8px;
  font-size: 15px;
  color: var(--text-primary);
  font-weight: 500;
}

.item-question .el-icon {
  margin-top: 3px;
  color: var(--accent-primary);
}

.item-answer {
  margin-bottom: 12px;
}

.answer-preview {
  font-size: 14px;
  color: var(--text-secondary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.item-footer {
  display: flex;
  justify-content: flex-end;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 80px 20px;
  background: var(--bg-card);
  border: 1px dashed var(--border-color);
  border-radius: var(--radius-xl);
}

.empty-state .el-icon {
  color: var(--text-muted);
  margin-bottom: 20px;
}

.empty-state h3 {
  font-family: var(--font-display);
  font-size: 18px;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.empty-state p {
  color: var(--text-secondary);
  margin-bottom: 24px;
}

/* 详情 */
.detail-content {
  max-height: 60vh;
  overflow-y: auto;
}

.detail-section {
  margin-bottom: 24px;
}

.detail-section h4 {
  font-family: var(--font-display);
  font-size: 14px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.detail-question {
  font-size: 16px;
  color: var(--text-primary);
  padding: 16px;
  background: var(--bg-tertiary);
  border-radius: var(--radius-md);
}

.detail-sources {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* Markdown 样式 */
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
}
</style>
