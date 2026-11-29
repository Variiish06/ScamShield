// AudioWorklet that passes microphone (or sample-file) audio to the page in 100 ms frames.
// The AudioContext runs at 16 kHz when the browser allows it; live.js resamples otherwise.
class PcmTap extends AudioWorkletProcessor {
  constructor() {
    super();
    this.frame = Math.round(sampleRate / 10);
    this.buf = new Float32Array(this.frame);
    this.n = 0;
  }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (ch) {
      for (let i = 0; i < ch.length; i++) {
        this.buf[this.n++] = ch[i];
        if (this.n === this.frame) {
          this.port.postMessage(this.buf.slice(0));
          this.n = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("pcm-tap", PcmTap);
