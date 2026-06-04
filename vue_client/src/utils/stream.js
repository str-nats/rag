/**
 * SSE 流式请求工具
 */
export function fetchStream(url, data, onMessage, onError, onComplete) {
  const token = localStorage.getItem('token')

  fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(data),
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()

      function read() {
        reader.read().then(({ done, value }) => {
          if (done) {
            onComplete?.()
            return
          }

          const text = decoder.decode(value, { stream: true })
          const lines = text.split('\n')

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const jsonStr = line.slice(6).trim()
                if (jsonStr) {
                  const data = JSON.parse(jsonStr)
                  onMessage(data)
                }
              } catch (e) {
                console.warn('解析 SSE 数据失败:', e)
              }
            }
          }

          read()
        })
      }

      read()
    })
    .catch((error) => {
      onError?.(error)
    })
}
