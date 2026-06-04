<template>
  <div class="document-page">
    <!-- 头部 -->
    <div class="header fade-in">
      <div class="header-left">
        <el-button link @click="router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <h2 class="page-title">{{ kbName }}</h2>
      </div>
      <el-button type="primary" @click="showUploadDialog">
        <el-icon><Upload /></el-icon>
        上传文档
      </el-button>
    </div>

    <!-- 文档列表 -->
    <el-table
      :data="documents"
      style="width: 100%"
      v-loading="loading"
      class="doc-table"
    >
      <el-table-column prop="file_name" label="文件名" min-width="200">
        <template #default="{ row }">
          <div class="file-name">
            <el-icon class="file-icon" :style="{ color: getFileColor(row.file_type) }">
              <Document />
            </el-icon>
            <span>{{ row.file_name }}</span>
          </div>
        </template>
      </el-table-column>

      <el-table-column prop="file_type" label="类型" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="getFileTypeTag(row.file_type)">
            {{ row.file_type.toUpperCase() }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column prop="file_size" label="大小" width="120">
        <template #default="{ row }">
          {{ formatFileSize(row.file_size) }}
        </template>
      </el-table-column>

      <el-table-column prop="status" label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)" size="small">
            {{ getStatusText(row.status) }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column prop="created_at" label="上传时间" width="180">
        <template #default="{ row }">
          {{ formatDateTime(row.created_at) }}
        </template>
      </el-table-column>

      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button type="danger" link @click="handleDelete(row)">
            <el-icon><Delete /></el-icon>
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 空状态 -->
    <div v-if="documents.length === 0 && !loading" class="empty-state">
      <el-icon :size="64"><Document /></el-icon>
      <h3>暂无文档</h3>
      <p>上传文档开始使用</p>
      <el-button type="primary" @click="showUploadDialog">
        <el-icon><Upload /></el-icon>
        上传文档
      </el-button>
    </div>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" title="上传文档" width="500px">
      <el-upload
        ref="uploadRef"
        drag
        multiple
        :auto-upload="false"
        :on-change="handleFileChange"
        :file-list="fileList"
        accept=".pdf,.docx,.xlsx,.txt,.md,.csv"
      >
        <el-icon class="el-icon--upload"><Upload /></el-icon>
        <div class="el-upload__text">
          将文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            支持 PDF、Word、Excel、TXT、MD、CSV 格式，单个文件不超过 50MB，可多选
          </div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="handleUpload">
          上传 {{ fileList.length > 0 ? `(${fileList.length} 个文件)` : '' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft,
  Upload,
  Document,
  Delete,
} from '@element-plus/icons-vue'
import { getDocumentList, uploadDocument, deleteDocument } from '@/api/document'
import { getKnowledgeDetail } from '@/api/knowledge'

const router = useRouter()
const route = useRoute()
const kbId = route.params.id
const kbName = ref('')
const documents = ref([])
const loading = ref(false)
const uploadDialogVisible = ref(false)
const uploading = ref(false)
const fileList = ref([])

const getFileColor = (type) => {
  const colors = {
    pdf: '#ef4444',
    docx: '#3b82f6',
    xlsx: '#22c55e',
    txt: '#6b7280',
    md: '#8b5cf6',
    csv: '#f59e0b',
  }
  return colors[type] || '#6b7280'
}

const getFileTypeTag = (type) => {
  const tags = {
    pdf: 'danger',
    docx: '',
    xlsx: 'success',
    txt: 'info',
    md: 'warning',
    csv: 'warning',
  }
  return tags[type] || 'info'
}

const getStatusType = (status) => {
  const types = {
    uploading: 'warning',
    vectorized: 'success',
    failed: 'danger',
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    uploading: '处理中',
    vectorized: '已就绪',
    failed: '失败',
  }
  return texts[status] || status
}

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let index = 0
  let size = bytes
  while (size >= 1024 && index < units.length - 1) {
    size /= 1024
    index++
  }
  return `${size.toFixed(1)} ${units[index]}`
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const fetchDocuments = async () => {
  loading.value = true
  try {
    const res = await getDocumentList(kbId)
    if (res.code === 200) {
      documents.value = res.data || []
    }
  } catch (error) {
    ElMessage.error('获取文档列表失败')
  } finally {
    loading.value = false
  }
}

const fetchKbName = async () => {
  try {
    const res = await getKnowledgeDetail(kbId)
    if (res.code === 200) {
      kbName.value = res.data.kb_name
    }
  } catch (error) {
    console.error('获取知识库详情失败:', error)
  }
}

const showUploadDialog = () => {
  fileList.value = []
  uploadDialogVisible.value = true
}

const handleFileChange = (file, uploadFileList) => {
  // Validate file size
  const maxSize = 50 * 1024 * 1024
  if (file.size > maxSize) {
    ElMessage.warning(`文件 ${file.name} 超过 50MB，已跳过`)
    return
  }
  fileList.value = uploadFileList
}

const handleUpload = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请选择文件')
    return
  }

  uploading.value = true
  let successCount = 0
  let failCount = 0

  for (const fileItem of fileList.value) {
    try {
      const formData = new FormData()
      formData.append('kb', kbId)
      formData.append('file', fileItem.raw)
      await uploadDocument(formData)
      successCount++
    } catch (error) {
      failCount++
      console.error(`上传失败: ${fileItem.name}`, error)
    }
  }

  uploading.value = false

  if (successCount > 0) {
    ElMessage.success(`成功上传 ${successCount} 个文件`)
  }
  if (failCount > 0) {
    ElMessage.error(`${failCount} 个文件上传失败`)
  }

  uploadDialogVisible.value = false
  fileList.value = []
  fetchDocuments()
}

const handleDelete = async (doc) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除文档"${doc.file_name}"吗？`,
      '确认删除',
      { type: 'warning' }
    )
    await deleteDocument(doc.id)
    ElMessage.success('删除成功')
    fetchDocuments()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  fetchKbName()
  fetchDocuments()
})
</script>

<style scoped>
.document-page {
  max-width: 1200px;
  margin: 0 auto;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.page-title {
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 600;
}

/* 表格样式 */
.doc-table {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  overflow: hidden;
}

.doc-table :deep(.el-table__header-wrapper) {
  background: var(--bg-tertiary);
}

.doc-table :deep(.el-table__row) {
  background: var(--bg-card);
}

.doc-table :deep(.el-table__row:hover > td) {
  background: var(--bg-tertiary) !important;
}

.file-name {
  display: flex;
  align-items: center;
  gap: 10px;
}

.file-icon {
  font-size: 20px;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 80px 20px;
  background: var(--bg-card);
  border: 1px dashed var(--border-color);
  border-radius: var(--radius-xl);
  margin-top: 20px;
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

/* 上传区域 */
.el-upload {
  width: 100%;
}

.el-upload :deep(.el-upload-dragger) {
  background: var(--bg-tertiary);
  border-color: var(--border-color);
  border-radius: var(--radius-md);
  padding: 40px;
}

.el-upload :deep(.el-upload-dragger:hover) {
  border-color: var(--accent-primary);
}

.el-upload__tip {
  color: var(--text-muted);
  font-size: 12px;
}
</style>
