<template>
  <div class="home">
    <!-- 欢迎区域 -->
    <div class="welcome-section fade-in">
      <div class="welcome-content">
        <h1 class="welcome-title">
          欢迎回来，<span class="highlight">{{ userStore.user?.nickname || userStore.user?.username }}</span>
        </h1>
        <p class="welcome-desc">企业智能知识库问答系统，让知识触手可及</p>
      </div>
      <div class="welcome-action">
        <el-button type="primary" size="large" @click="router.push('/chat')">
          <el-icon><ChatDotRound /></el-icon>
          开始问答
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div v-for="(stat, index) in stats" :key="stat.label" class="stat-card" :style="{ animationDelay: `${index * 0.1}s` }">
        <div class="stat-icon" :style="{ background: stat.gradient }">
          <el-icon :size="24"><component :is="stat.icon" /></el-icon>
        </div>
        <div class="stat-info">
          <span class="stat-value">{{ stat.value }}</span>
          <span class="stat-label">{{ stat.label }}</span>
        </div>
      </div>
    </div>

    <!-- 图表区域 -->
    <div class="charts-section fade-in">
      <div class="chart-card">
        <h3 class="section-title">7日问答趋势</h3>
        <div ref="trendChartRef" class="chart-container"></div>
      </div>
      <div class="chart-card">
        <h3 class="section-title">知识库文档分布</h3>
        <div ref="pieChartRef" class="chart-container"></div>
      </div>
    </div>

    <!-- 快速入口 -->
    <div class="quick-actions fade-in">
      <h3 class="section-title">快速入口</h3>
      <div class="actions-grid">
        <div
          v-for="action in quickActions"
          :key="action.title"
          class="action-card"
          @click="router.push(action.path)"
        >
          <div class="action-icon" :style="{ background: action.gradient }">
            <el-icon :size="28"><component :is="action.icon" /></el-icon>
          </div>
          <h4 class="action-title">{{ action.title }}</h4>
          <p class="action-desc">{{ action.desc }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import * as echarts from 'echarts'
import {
  ChatDotRound,
  FolderOpened,
  Document,
  User,
  DataLine,
} from '@element-plus/icons-vue'
import { getStats } from '@/api/stats'

const router = useRouter()
const userStore = useUserStore()

// 图表引用
const trendChartRef = ref(null)
const pieChartRef = ref(null)
let trendChart = null
let pieChart = null

// 统计数据
const statsData = ref({
  chat_trend: [],
  kb_docs: []
})

const stats = ref([
  { label: '知识库', value: 0, icon: FolderOpened, gradient: 'linear-gradient(135deg, #06b6d4, #0891b2)' },
  { label: '文档数', value: 0, icon: Document, gradient: 'linear-gradient(135deg, #8b5cf6, #7c3aed)' },
  { label: '今日问答', value: 0, icon: ChatDotRound, gradient: 'linear-gradient(135deg, #f59e0b, #d97706)' },
  { label: '用户数', value: 0, icon: User, gradient: 'linear-gradient(135deg, #10b981, #059669)' },
])

const quickActions = [
  {
    title: '智能问答',
    desc: '基于知识库的 AI 问答',
    icon: ChatDotRound,
    path: '/chat',
    gradient: 'linear-gradient(135deg, rgba(6, 182, 212, 0.2), rgba(139, 92, 246, 0.2))',
  },
  {
    title: '知识库管理',
    desc: '创建和管理知识库',
    icon: FolderOpened,
    path: '/knowledge',
    gradient: 'linear-gradient(135deg, rgba(139, 92, 246, 0.2), rgba(236, 72, 153, 0.2))',
  },
  {
    title: '数据统计',
    desc: '查看系统使用数据',
    icon: DataLine,
    path: '/',
    gradient: 'linear-gradient(135deg, rgba(245, 158, 11, 0.2), rgba(239, 68, 68, 0.2))',
  },
]

// 初始化趋势图
const initTrendChart = () => {
  if (!trendChartRef.value) return

  trendChart = echarts.init(trendChartRef.value)

  const dates = statsData.value.chat_trend.map(item => item.date)
  const counts = statsData.value.chat_trend.map(item => item.count)

  const option = {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(15, 23, 42, 0.9)',
      borderColor: 'rgba(6, 182, 212, 0.3)',
      textStyle: { color: '#e2e8f0' }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '10%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: dates,
      axisLine: { lineStyle: { color: '#334155' } },
      axisLabel: { color: '#94a3b8' }
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      axisLine: { lineStyle: { color: '#334155' } },
      axisLabel: { color: '#94a3b8' },
      splitLine: { lineStyle: { color: '#1e293b' } }
    },
    series: [{
      data: counts,
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 8,
      lineStyle: {
        color: '#06b6d4',
        width: 3
      },
      itemStyle: {
        color: '#06b6d4',
        borderColor: '#0e7490',
        borderWidth: 2
      },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(6, 182, 212, 0.4)' },
          { offset: 1, color: 'rgba(6, 182, 212, 0.05)' }
        ])
      }
    }]
  }

  trendChart.setOption(option)
}

// 初始化饼图
const initPieChart = () => {
  if (!pieChartRef.value) return

  pieChart = echarts.init(pieChartRef.value)

  const data = statsData.value.kb_docs.map(item => ({
    name: item.kb_name,
    value: item.doc_count
  }))

  const colors = ['#06b6d4', '#8b5cf6', '#f59e0b', '#10b981', '#ef4444', '#ec4899']

  const option = {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(15, 23, 42, 0.9)',
      borderColor: 'rgba(6, 182, 212, 0.3)',
      textStyle: { color: '#e2e8f0' },
      formatter: '{b}: {c} 个文档 ({d}%)'
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      textStyle: { color: '#94a3b8' }
    },
    series: [{
      name: '知识库文档',
      type: 'pie',
      radius: ['45%', '70%'],
      center: ['40%', '50%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 6,
        borderColor: '#0f172a',
        borderWidth: 2
      },
      label: {
        show: false
      },
      emphasis: {
        label: {
          show: true,
          fontSize: 14,
          fontWeight: 'bold',
          color: '#e2e8f0'
        },
        itemStyle: {
          shadowBlur: 10,
          shadowOffsetX: 0,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      },
      data: data,
      color: colors
    }]
  }

  pieChart.setOption(option)
}

const fetchStats = async () => {
  try {
    const res = await getStats()
    if (res.code === 200) {
      const data = res.data
      stats.value[0].value = data.kb_count || 0
      stats.value[1].value = data.doc_count || 0
      stats.value[2].value = data.today_chat_count || 0
      stats.value[3].value = data.user_count || 0

      // 保存图表数据
      statsData.value.chat_trend = data.chat_trend || []
      statsData.value.kb_docs = data.kb_docs || []

      // 初始化图表
      await nextTick()
      initTrendChart()
      initPieChart()
    }
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

// 窗口大小变化时重绘图表
const handleResize = () => {
  trendChart?.resize()
  pieChart?.resize()
}

onMounted(() => {
  fetchStats()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
  pieChart?.dispose()
})
</script>

<style scoped>
.home {
  max-width: 1200px;
  margin: 0 auto;
}

/* 欢迎区域 */
.welcome-section {
  background: linear-gradient(135deg, var(--bg-card), var(--bg-tertiary));
  border: 1px solid var(--border-color);
  border-radius: var(--radius-xl);
  padding: 40px;
  margin-bottom: 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: relative;
  overflow: hidden;
}

.welcome-section::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -20%;
  width: 400px;
  height: 400px;
  background: radial-gradient(circle, rgba(6, 182, 212, 0.15), transparent 70%);
  pointer-events: none;
}

.welcome-title {
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.highlight {
  background: var(--accent-gradient);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.welcome-desc {
  color: var(--text-secondary);
  font-size: 16px;
}

/* 统计卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 32px;
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  animation: fadeIn 0.5s ease-out backwards;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.stat-value {
  display: block;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
}

.stat-label {
  font-size: 14px;
  color: var(--text-secondary);
}

/* 图表区域 */
.charts-section {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 32px;
}

.chart-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 24px;
}

.chart-container {
  width: 100%;
  height: 300px;
}

/* 快速入口 */
.section-title {
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 20px;
}

.actions-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}

.action-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 32px 24px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s ease;
}

.action-card:hover {
  transform: translateY(-6px);
  box-shadow: var(--shadow-lg);
  border-color: var(--accent-primary);
}

.action-icon {
  width: 72px;
  height: 72px;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20px;
  color: var(--accent-primary);
}

.action-title {
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.action-desc {
  font-size: 14px;
  color: var(--text-secondary);
}
</style>
