// Same tokens as the inline config in src.html (used by build.sh to compile index.html)
module.exports = {
  content: ['./src.html'],
  theme: {
    extend: {
      colors: {
        canvas: '#FAFAFA', surface: '#FFFFFF', line: '#E5E7EB', concrete: '#F3F4F6', frame: '#F4F5F7',
        carbon: '#0F1115', ink: '#111318', slate: '#525866', apx: '#FF4D00', steel: '#0284C7'
      },
      fontFamily: {
        head: ['"Space Grotesk"', 'Inter', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace']
      },
      borderRadius: { card: '8px', btn: '6px', hero: '12px' },
      maxWidth: { shell: '1280px' },
      letterSpacing: { tightest: '-0.025em' }
    }
  }
};
