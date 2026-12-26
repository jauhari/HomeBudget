import { createHash } from 'node:crypto'
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import vue from '@vitejs/plugin-vue'
import { defineConfig, type Plugin } from 'vite'

/** Menulis daftar semua berkas hasil build ke service worker, supaya aplikasi jalan penuh tanpa internet. */
function offline(): Plugin {
  return {
    name: 'offline',
    apply: 'build',
    closeBundle() {
      const root = 'dist'
      const files = readdirSync(root, { recursive: true, withFileTypes: true })
        .filter((f) => f.isFile() && !/^(sw\.js|.*LICENSE.*|.*\.map)$/.test(f.name))
        .map((f) => relative(root, join(f.parentPath, f.name)).replaceAll('\\', '/')).sort()
      const hash = createHash('sha256')
      for (const f of files) hash.update(f).update(readFileSync(join(root, f)))
      const sw = readFileSync('src/sw.js', 'utf8').replace('__FILES__', JSON.stringify(['./', ...files])).replace('__VERSION__', hash.digest('hex').slice(0, 12))
      writeFileSync(join(root, 'sw.js'), sw)
    },
  }
}

export default defineConfig({
  // Alamat relatif: bisa dipasang di subfolder mana pun.
  base: './',
  plugins: [vue(), offline()],
  build: { target: 'es2022', assetsInlineLimit: 0, modulePreload: { polyfill: false } },
})
