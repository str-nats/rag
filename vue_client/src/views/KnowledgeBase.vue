<template>
  <div class="knowledge-base">
    <!-- 头部操作区 -->
    <div class="header fade-in">
      <div class="header-left">
        <el-input
          v-model="searchQuery"
          placeholder="搜索知识库..."
          :prefix-icon="Search"
          clearable
          class="search-input"
        />
      </div>
      <el-button type="primary" @click="showCreateDialog">
        <el-icon><Plus /></el-icon>
        创建知识库
      </el-button>
    </div>

    <!-- 知识库列表 -->
    <div class="kb-grid">
      <div
        v-for="(kb, index) in knowledgeBases"
        :key="kb.id"
        class="kb-card"
        :style="{ animationDelay: `${index * 0.05}s` }"
        @click="goToDocuments(kb.id)"
      >
        <div class="kb-header">
          <div class="kb-icon">
            <el-icon :size="24"><FolderOpened /></el-icon>
          </div>
          <el-dropdown trigger="click" @command="(cmd) => handleCommand(cmd, kb)">
            <el-button link @click.stop>
              <el-icon><MoreFilled /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">
                  <el-icon><Edit /></el-icon>
                  编辑
                </el-dropdown-item>
                <el-dropdown-item command="delete" divided>
                  <el-icon><Delete /></el-icon>
                  删除
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>

        <h3 class="kb-name">{{ kb.kb_name }}</h3>
        <p class="kb-desc">{{ kb.description || '暂无描述' }}</p>

        <div class="kb-footer">
          <span class="kb-docs">
            <el-icon><Document /></el-icon>
            {{ kb.doc_count }} 个文档
          </span>
          <span class="kb-time">{{ formatDate(kb.created_at) }}</span>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="knowledgeBases.length === 0 && !loading" class="empty-state">
        <el-icon :size="64" class="empty-icon"><FolderOpened /></el-icon>
        <h3>暂无知识库</h3>
        <p>创建第一个知识库开始使用</p>
        <el-button type="primary" @click="showCreateDialog">
          <el-icon><Plus /></el-icon>
          创建知识库
        </el-button>
      </div>
    </div>

    <!-- 创建/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEditing ? '编辑知识库' : '创建知识库'"
      width="500px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="kb_name">
          <el-input v-model="form.kb_name" placeholder="请输入知识库名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="请输入知识库描述"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">
          {{ isEditing ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Plus,
  FolderOpened,
  MoreFilled,
  Edit,
  Delete,
  Document,
} from '@element-plus/icons-vue'
import {
  getKnowledgeList,
  createKnowledge,
  updateKnowledge,
  deleteKnowledge,
} from '@/api/knowledge'

const router = useRouter()
const searchQuery = ref('')
const knowledgeBases = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const isEditing = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const currentId = ref(null)

const form = reactive({
  kb_name: '',
  description: '',
})

const rules = {
  kb_name: [{ required: true, message: '请输入知识库名称', trigger: 'blur' }],
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN')
}

const fetchKnowledgeBases = async () => {
  loading.value = true
  try {
    const res = await getKnowledgeList({ search: searchQuery.value })
    if (res.code === 200) {
      knowledgeBases.value = res.data || []
    }
  } catch (error) {
    ElMessage.error('获取知识库列表失败')
  } finally {
    loading.value = false
  }
}

const showCreateDialog = () => {
  isEditing.value = false
  currentId.value = null
  form.kb_name = ''
  form.description = ''
  dialogVisible.value = true
}

const showEditDialog = (kb) => {
  isEditing.value = true
  currentId.value = kb.id
  form.kb_name = kb.kb_name
  form.description = kb.description
  dialogVisible.value = true
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (isEditing.value) {
      await updateKnowledge(currentId.value, form)
      ElMessage.success('更新成功')
    } else {
      await createKnowledge(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchKnowledgeBases()
  } catch (error) {
    ElMessage.error(isEditing.value ? '更新失败' : '创建失败')
  } finally {
    submitting.value = false
  }
}

const handleDelete = async (kb) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除知识库"${kb.kb_name}"吗？此操作不可恢复。`,
      '确认删除',
      { type: 'warning' }
    )
    await deleteKnowledge(kb.id)
    ElMessage.success('删除成功')
    fetchKnowledgeBases()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleCommand = (cmd, kb) => {
  if (cmd === 'edit') {
    showEditDialog(kb)
  } else if (cmd === 'delete') {
    handleDelete(kb)
  }
}

const goToDocuments = (id) => {
  router.push(`/knowledge/${id}/documents`)
}

onMounted(() => {
  fetchKnowledgeBases()
})
</script>

<style scoped>
.knowledge-base {
  max-width: 1200px;
  margin: 0 auto;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.search-input {
  width: 300px;
}

/* 知识库网格 */
.kb-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
}

.kb-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 24px;
  cursor: pointer;
  transition: all 0.3s ease;
  animation: fadeIn 0.5s ease-out backwards;
}

.kb-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
  border-color: var(--accent-primary);
}

.kb-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.kb-icon {
  width: 48px;
  height: 48px;
  background: rgba(6, 182, 212, 0.1);
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--accent-primary);
}

.kb-name {
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.kb-desc {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 20px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.kb-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 16px;
  border-top: 1px solid var(--border-color);
}

.kb-docs {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-muted);
}

.kb-time {
  font-size: 13px;
  color: var(--text-muted);
}

/* 空状态 */
.empty-state {
  grid-column: 1 / -1;
  text-align: center;
  padding: 80px 20px;
  background: var(--bg-card);
  border: 1px dashed var(--border-color);
  border-radius: var(--radius-xl);
}

.empty-icon {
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
</style>
