<script setup>
import { computed, onMounted, reactive, ref } from 'vue'

const info = ref(null)
const infoError = ref('')
const form = reactive({ neighborhood: '', areaM2: '', yearBuilt: '' })
const estimate = ref(null)
const estimateError = ref('')
const pending = ref(false)
const money = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
const number = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 6 })
const period = computed(() => info.value ? `${info.value.dataStartYear}–${info.value.dataEndYear}` : '')

async function request(path, options) {
  const response = await fetch(`/api${path}`, options)
  const body = await response.json().catch(() => null)
  if (!response.ok || !body) {
    throw new Error(body?.message || '暂时无法连接估价服务，请稍后重试。')
  }
  return body
}

async function loadInfo() {
  infoError.value = ''
  try {
    info.value = await request('/model-info')
  } catch (error) {
    infoError.value = error.message === 'Failed to fetch' ? '暂时无法连接估价服务，请稍后重试。' : error.message
  }
}

function fillExample() {
  Object.assign(form, { neighborhood: 'NAmes', areaM2: 120, yearBuilt: 1965 })
  estimateError.value = ''
}

async function submit() {
  if (pending.value || !info.value) return
  const input = { ...form }
  estimateError.value = ''
  estimate.value = null
  if (!Number.isFinite(input.areaM2) || input.areaM2 <= 0) {
    estimateError.value = '请输入大于 0 的居住面积。'
    return
  }
  if (!Number.isInteger(input.yearBuilt) || input.yearBuilt < 1 || input.yearBuilt > info.value.maxYearBuilt) {
    estimateError.value = `请输入 1 至 ${info.value.maxYearBuilt} 之间的整数年份。`
    return
  }
  pending.value = true
  try {
    const result = await request('/predictions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
    })
    estimate.value = { ...result, input }
  } catch (error) {
    estimateError.value = error.message === 'Failed to fetch' ? '暂时无法连接估价服务，请稍后重试。' : error.message
  } finally {
    pending.value = false
  }
}

onMounted(loadInfo)
</script>

<template>
  <div class="shell">
    <header class="masthead">
      <span class="wordmark">AMES<span class="wordmark-dot">.</span></span>
      <span>美国 · 爱荷华州</span>
    </header>

    <main>
      <section class="intro" aria-labelledby="page-title">
        <h1 id="page-title">Ames 房价估算</h1>
        <p>根据社区、居住面积和建成年份，估算住宅的历史成交价格。</p>
      </section>

      <div class="workspace">
        <section class="form-panel" aria-labelledby="form-title">
          <div class="panel-heading">
            <h2 id="form-title">房屋资料</h2>
            <button type="button" class="text-button" :disabled="!info || pending" @click="fillExample">填入示例</button>
          </div>

          <form @submit.prevent="submit">
            <fieldset :disabled="!info || pending">
              <div class="field">
                <label for="neighborhood">社区</label>
                <select id="neighborhood" v-model="form.neighborhood" required>
                  <option disabled value="">请选择社区</option>
                  <option v-for="neighborhood in info?.neighborhoods ?? []" :key="neighborhood" :value="neighborhood">
                    {{ neighborhood === 'NAmes' ? 'North Ames (NAmes)' : neighborhood }}
                  </option>
                </select>
              </div>

              <div class="field">
                <label for="area">地面以上居住面积</label>
                <div class="with-unit">
                  <input id="area" v-model.number="form.areaM2" type="number" step="any" inputmode="decimal" placeholder="例如 120" aria-describedby="area-hint" required />
                  <span aria-hidden="true">m²</span>
                </div>
                <small id="area-hint">单位为平方米，不含地下室。</small>
              </div>

              <div class="field">
                <label for="year">建成年份</label>
                <input id="year" v-model.number="form.yearBuilt" type="number" min="1" :max="info?.maxYearBuilt" step="1" inputmode="numeric" placeholder="例如 1965" required />
              </div>

              <button class="primary" type="submit">{{ pending ? '正在估算…' : '估算房价' }}<span aria-hidden="true">↗</span></button>
            </fieldset>
            <p v-if="estimateError" class="error" role="alert">{{ estimateError }}</p>
          </form>
          <div v-if="infoError" class="error" role="alert">
            {{ infoError }} <button class="text-button" type="button" @click="loadInfo">重试</button>
          </div>
          <p v-else-if="!info" class="loading" role="status">正在读取可选社区…</p>
        </section>

        <section class="result-panel" aria-labelledby="result-title" aria-live="polite" :aria-busy="pending">
          <div class="panel-heading">
            <h2 id="result-title">估算结果</h2>
            <span class="currency">USD</span>
          </div>
          <dl v-if="estimate" class="amounts">
            <div>
              <dt>预估成交总价</dt>
              <dd class="total">{{ money.format(estimate.totalUsd) }}</dd>
            </div>
            <div>
              <dt>每平方米单价</dt>
              <dd class="unit">{{ money.format(estimate.unitUsdPerM2) }} <span>/ m²</span></dd>
            </div>
          </dl>
          <p v-else class="empty">{{ pending ? '正在计算预估总价和单价…' : '填写房屋资料后，这里会显示预估总价和单价。' }}</p>
          <p v-if="estimate" class="estimate-input">
            {{ estimate.input.neighborhood }} · {{ number.format(estimate.input.areaM2) }} m² · {{ estimate.input.yearBuilt }} 年建成
          </p>
          <p class="market-note">
            {{ period ? `基于 ${period} 年 Ames 住宅成交，仅供历史估价演示。` : '本工具用于 Ames 住宅历史估价演示。' }}
          </p>
        </section>
      </div>
    </main>
    <footer>数据来源 <a href="https://jse.amstat.org/v19n3/decock.pdf">Ames Housing</a></footer>
  </div>
</template>
