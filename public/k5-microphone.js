// Only the mono input is read. The output remains silent, avoiding feedback.
class K5Microphone extends AudioWorkletProcessor {
  constructor() {
    super()
    this.frame = new Int16Array(512)
    this.offset = 0
    this.stopped = false
    this.port.onmessage = () => {
      this.stopped = true
      if (this.offset) this.port.postMessage(this.frame.buffer)
      this.port.postMessage('finish')
    }
  }

  process(inputs) {
    if (this.stopped) return false
    const samples = inputs[0][0]
    if (!samples) return true
    for (const sample of samples) {
      this.frame[this.offset++] = Math.round(Math.max(-1, Math.min(1, sample)) * 32767)
      if (this.offset === this.frame.length) {
        this.port.postMessage(this.frame.buffer, [this.frame.buffer])
        this.frame = new Int16Array(512)
        this.offset = 0
      }
    }
    return true
  }
}

registerProcessor('k5-microphone', K5Microphone)
