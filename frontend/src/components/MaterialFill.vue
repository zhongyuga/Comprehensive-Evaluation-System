<template>
  <div class="material-container">
    <!-- 【本次新增】：全站通道关闭横幅 -->
    <el-alert
      v-if="!isSystemOpen"
      title="🚨 系统填报已结束！当前页面仅供查看与核对分数，无法进行任何提交或修改操作。"
      type="error"
      show-icon
      :closable="false"
      style="margin-bottom: 15px;"
    />

    <!-- 核心魔法：@tab-change="fetchStudentData" 让学生每次点标签页都会自动拉取最新数据 -->
    <el-tabs v-model="activeTab" class="custom-tabs" @tab-change="fetchStudentData">
      
      <!-- ==================== 标签页 1：各项材料填报中心 ==================== -->
      <el-tab-pane label="📝 素质测评项目填报" name="fill">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
          <h3 style="margin: 0; color: #303133;">2026学年素质测评填报 - 化材学院应化2501班</h3>
          <el-button type="success" plain @click="fetchStudentData">↻ 刷新最新数据</el-button>
        </div>
        
        <div v-for="(group, category) in groupedItems" :key="category" class="category-block">
          <div class="category-title">
            <span style="color: #409EFF; margin-right: 8px;">★</span>{{ category }}
          </div>
          <div class="item-list">
            <div v-for="item in group" :key="item.id" class="item-row">
              <span class="item-name">{{ item.name }}</span>
              <div style="display: flex; align-items: center; gap: 10px;">
                <!-- 如果有填报记录，则显示对应状态的标签 -->
                <template v-if="getItemRecord(item.id)">
                  <el-tag v-if="getItemRecord(item.id).status === 'pending'" type="warning" size="small">已填报，审核中</el-tag>
                  <el-tag v-else-if="getItemRecord(item.id).status === 'approved'" type="success" size="small">审核通过</el-tag>
                  <el-tag v-else type="danger" size="small">已驳回，请去明细看原因</el-tag>
                  <!-- 按钮文字也随之变成“修改”以防学生想重交 -->
                  <el-button type="primary" plain size="small" @click="openDialog(item)">修改并重交</el-button>
                </template>
                <!-- 如果没有填报记录，就只显示普通的去填报 -->
                <el-button v-else type="primary" size="small" @click="openDialog(item)">去填报</el-button>
              </div>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <!-- ==================== 标签页 2：我的实时得分与审核进度 ==================== -->
      <el-tab-pane label="📊 我的填报明细与实时得分" name="my-scores">
        <div class="score-card">
          <div class="score-title">我的综评实时预估总分</div>
          <div class="score-number">{{ myTotalScore }} 分</div>
          <div class="score-tip">* 注：被管理员驳回的分数将不计入总分，通过后正式生效。</div>
          <div style="font-size: 12px; color: #909399; margin-top: 5px; text-align: center; letter-spacing: 1px;">
            * 此分数仅供参考，请以学校系统最终核算分数为准
          </div>
        </div>

        <el-table :data="myRecords" border stripe style="width: 100%; margin-top: 20px;">
          <el-table-column label="申报项目名称" width="200">
            <template #default="scope">
              <span class="bold-text">{{ getItemName(scope.row.item_id) }}</span>
            </template>
          </el-table-column>
          
          <el-table-column label="填报内容详情">
            <template #default="scope">
              <span>{{ formatData(scope.row.student_data) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="系统计算得分" width="130" align="center">
            <template #default="scope">
              <el-tag type="success" size="large" effect="dark">{{ scope.row.calculated_score }} 分</el-tag>
            </template>
          </el-table-column>

          <el-table-column label="审核状态" width="150" align="center">
            <template #default="scope">
              <el-tag v-if="scope.row.status === 'pending'" type="warning">初审中</el-tag>
              <el-tag v-else-if="scope.row.status === 'approved'" type="success">已通过</el-tag>
              <div v-else>
                <el-tag type="danger">已驳回</el-tag>
                <div style="color: #F56C6C; font-size: 12px; margin-top: 5px; font-weight: bold;">
                  原因: {{ scope.row.student_data?.reject_reason || '材料不合规' }}
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="佐证材料" width="130" align="center">
            <template #default="scope">
              <el-link type="primary" :href="'http://39.96.22.78:8000/' + scope.row.proof_url" target="_blank" v-if="scope.row.proof_url">
                查看凭证
              </el-link>
              <span v-else style="color: #909399; font-size: 12px;">未交材料</span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

    </el-tabs>

    <!-- 填报弹窗 -->
    <el-dialog v-model="dialogVisible" :title="'填报 - ' + currentItem?.name" width="550px">
      <el-form label-width="120px">
        <el-form-item label="填报选项">
          <el-radio-group v-model="hasExperience">
            <el-radio :label="true">有相关经历 (需传材料)</el-radio>
            <el-radio :label="false">无此经历 (自动记0分)</el-radio>
          </el-radio-group>
        </el-form-item>

        <div v-if="hasExperience">
          <el-form-item v-if="currentItem?.input_type === 'select'" label="具体完成情况">
            <el-select v-model="formData.label" placeholder="请选择" style="width: 100%;">
              <el-option v-for="opt in currentItem.config.options" :key="opt.label" :label="opt.label" :value="opt.label" />
            </el-select>
          </el-form-item>
          
          <el-form-item v-if="currentItem?.input_type === 'manual'" label="自评分数">
            <el-input-number v-model="formData.score" :min="currentItem.config.min_score" :max="currentItem.config.max_score" :step="currentItem.config.step" />
            <span style="margin-left: 10px; color: #909399; font-size: 12px;">(最高 {{ currentItem.config.max_score }} 分)</span>
          </el-form-item>
          
          <template v-if="currentItem?.input_type === 'matrix'">
            <el-form-item label="比赛/论文级别">
              <el-select v-model="formData.level" style="width: 100%;"><el-option v-for="(val, key) in currentItem.config.level_coeffs" :key="key" :label="key" :value="key" /></el-select>
            </el-form-item>
            <el-form-item label="等级/分区">
              <el-select v-model="formData.award" style="width: 100%;"><el-option v-for="(val, key) in currentItem.config.base_scores" :key="key" :label="key" :value="key" /></el-select>
            </el-form-item>
            <el-form-item label="排位归属">
              <el-select v-model="formData.rank" style="width: 100%;"><el-option v-for="(val, key) in currentItem.config.rank_coeffs" :key="key" :label="key === '6+' ? '第六及以后' : key" :value="key" /></el-select>
            </el-form-item>
          </template>

          <el-form-item label="佐证材料">
            <el-upload action="#" :auto-upload="false" limit="1" accept=".jpg,.jpeg,.png,.pdf" :on-change="handleFileChange" style="width: 100%;">
              <el-button size="small" type="success" plain>点击上传真实凭证</el-button>
              <template #tip>
                <div class="el-upload__tip" style="color: #E6A23C;">* 仅支持 JPG/PNG/PDF 格式，且大小不超过 5MB</div>
              </template>
            </el-upload>
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <!-- 【本次新增】：禁用按钮逻辑 -->
        <el-button type="primary" @click="submitRecord" :disabled="!isSystemOpen">确认提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const activeTab = ref('fill')
const items = ref([])
const myRecords = ref([])
const myTotalScore = ref(0)
const isSystemOpen = ref(true) // 核心变量

const fetchStudentData = async () => {
  const currentUserId = localStorage.getItem('username')
  try {
    // 拉取后端最新开关状态
    const resStatus = await axios.get('http://39.96.22.78:8000/system_status')
    isSystemOpen.value = resStatus.data.is_open

    const resItems = await axios.get('http://39.96.22.78:8000/items/')
    items.value = resItems.data

    // 已修复缺失的冒号
    const resMy = await axios.get(`http://39.96.22.78:8000/records/student/${currentUserId}`)
    myRecords.value = resMy.data.records
    myTotalScore.value = resMy.data.total_score
  } catch (error) {
    ElMessage.error('获取个人填报数据失败')
  }
}

onMounted(() => {
  fetchStudentData()
})

const groupedItems = computed(() => {
  const groups = {}
  items.value.forEach(item => { if (!groups[item.category]) groups[item.category] = []; groups[item.category].push(item) })
  return groups
})

const getItemName = (itemId) => {
  const item = items.value.find(i => i.id === itemId)
  return item ? item.name : '未知项目'
}
// 快速找出某个项目当前是否已经填报，以及它的状态
const getItemRecord = (itemId) => {
  return myRecords.value.find(record => record.item_id === itemId)
}
const formatData = (data) => {
  if (!data || Object.keys(data).length === 0) return '无'
  const displayData = { ...data }
  delete displayData.audited_by
  delete displayData.reject_reason
  return Object.values(displayData).join(' - ')
}

const dialogVisible = ref(false)
const currentItem = ref(null)
const formData = ref({})
const uploadedFileName = ref('')
const hasExperience = ref(true) 
const rawFile = ref(null)

const openDialog = (item) => {
  // 如果大门已经关了，拦住并提醒，不准打开填报弹窗
  if (!isSystemOpen.value) {
    ElMessage.warning('系统填报通道已关闭！')
    return
  }
  
  currentItem.value = item
  formData.value = {}
  uploadedFileName.value = ''
  rawFile.value = null
  hasExperience.value = true
  dialogVisible.value = true
}

const handleFileChange = (file, uploadFiles) => { 
  const isValidType = ['image/jpeg', 'image/png', 'application/pdf'].includes(file.raw.type)
  const isLt5M = file.raw.size / 1024 / 1024 < 5

  if (!isValidType) {
    ElMessage.error('上传佐证材料只能是 JPG / PNG / PDF 格式！')
    uploadFiles.pop()
    return
  }
  if (!isLt5M) {
    ElMessage.error('上传佐证材料大小不能超过 5MB！')
    uploadFiles.pop()
    return
  }

  uploadedFileName.value = file.name
  rawFile.value = file.raw
}

const submitRecord = async () => {
  if (!isSystemOpen.value) return // 二次防守
  const currentUserId = localStorage.getItem('username')
  let finalData = hasExperience.value ? formData.value : { label: '无相关经历' }
  let finalProof = null
  
  try {
    if (hasExperience.value && rawFile.value) {
      const fileData = new FormData()
      fileData.append('file', rawFile.value)
      const uploadRes = await axios.post('http://39.96.22.78:8000/upload', fileData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      finalProof = uploadRes.data.url
    }

    await axios.post('http://39.96.22.78:8000/records/', {
      user_id: currentUserId, 
      item_id: currentItem.value.id,
      student_data: finalData,
      proof_url: finalProof
    })
    
    ElMessage.success('提交与佐证材料上传成功！')
    dialogVisible.value = false
    fetchStudentData()
  } catch (error) { 
    ElMessage.error(error.response?.data?.detail || '提交失败，请检查网络！') 
  }
}
</script>

<style scoped>
.material-container { padding: 10px; }
.custom-tabs { background-color: #fff; padding: 20px; border-radius: 8px; }
.category-block { border: 1px dashed #dcdfe6; border-radius: 4px; padding: 20px; margin-bottom: 20px; background-color: #fafafa; }
.category-title { font-size: 16px; font-weight: bold; margin-bottom: 15px; color: #303133; }
.item-list { display: flex; flex-direction: column; gap: 10px; }
.item-row { display: flex; justify-content: space-between; align-items: center; background: white; padding: 10px 15px; border-radius: 4px; border: 1px solid #ebeef5; }
.item-name { font-size: 14px; color: #606266; }
.score-card { background: linear-gradient(135deg, #409EFF 0%, #66b1ff 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; box-shadow: 0 4px 12px rgba(64,158,255,0.3); }
.score-title { font-size: 16px; margin-bottom: 5px; opacity: 0.9; }
.score-number { font-size: 36px; font-weight: bold; margin-bottom: 8px; }
.score-tip { font-size: 12px; opacity: 0.8; }
.bold-text { font-weight: bold; color: #303133; }
</style>