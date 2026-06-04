<template>
  <router-view />
</template>

<style>
:root {
  /* 主色调 */
  --bg-primary: #0a0e1a;
  --bg-secondary: #111827;
  --bg-tertiary: #1a2332;
  --bg-card: #1e293b;

  /* 强调色 */
  --accent-primary: #06b6d4;
  --accent-secondary: #8b5cf6;
  --accent-gradient: linear-gradient(135deg, #06b6d4, #8b5cf6);

  /* 文字颜色 */
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;

  /* 边框 */
  --border-color: rgba(148, 163, 184, 0.1);
  --border-active: rgba(6, 182, 212, 0.5);

  /* 阴影 */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.4);
  --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.5);
  --shadow-glow: 0 0 20px rgba(6, 182, 212, 0.3);

  /* 字体 */
  --font-display: 'DM Sans', sans-serif;
  --font-body: 'IBM Plex Sans', sans-serif;

  /* 间距 */
  --spacing-xs: 4px;
  --spacing-sm: 8px;
  --spacing-md: 16px;
  --spacing-lg: 24px;
  --spacing-xl: 32px;
  --spacing-2xl: 48px;

  /* 圆角 */
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --radius-xl: 24px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body {
  height: 100%;
  font-family: var(--font-body);
  background-color: var(--bg-primary);
  color: var(--text-primary);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

#app {
  height: 100%;
}

/* 滚动条样式 */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-track {
  background: transparent;
}

::-webkit-scrollbar-thumb {
  background: var(--text-muted);
  border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--text-secondary);
}

/* Element Plus 深色主题覆盖 */
.el-button--primary {
  background: var(--accent-gradient) !important;
  border: none !important;
}

.el-button--primary:hover {
  opacity: 0.9;
  box-shadow: var(--shadow-glow);
}

.el-input__wrapper {
  background-color: var(--bg-tertiary) !important;
  box-shadow: 0 0 0 1px var(--border-color) inset !important;
}

.el-input__wrapper:hover {
  box-shadow: 0 0 0 1px var(--border-active) inset !important;
}

.el-input__wrapper.is-focus {
  box-shadow: 0 0 0 1px var(--accent-primary) inset !important;
}

.el-input__inner {
  color: var(--text-primary) !important;
}

.el-dialog {
  background-color: var(--bg-secondary) !important;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg) !important;
}

.el-dialog__title {
  color: var(--text-primary) !important;
}

.el-message-box {
  background-color: var(--bg-secondary) !important;
  border: 1px solid var(--border-color);
}

/* 动画关键帧 */
@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes slideInLeft {
  from {
    opacity: 0;
    transform: translateX(-20px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

@keyframes shimmer {
  0% {
    background-position: -200% 0;
  }
  100% {
    background-position: 200% 0;
  }
}

.fade-in {
  animation: fadeIn 0.3s ease-out;
}

.slide-in-left {
  animation: slideInLeft 0.3s ease-out;
}
</style>
