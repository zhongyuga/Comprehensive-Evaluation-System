<template>
  <div class="admin-container">
    <!-- 给管理员加一个显眼的全局刷新按钮 -->
    <div style="display: flex; justify-content: flex-end; margin-bottom: 10px; gap: 15px; align-items: center;">
      <!-- 只有超管能看到的全局总闸 -->
      <el-switch
        v-if="isSuperAdmin"
        v-model="isSystemOpen"
        active-text="填报通道已开启"
        inactive-text="填报通道已关闭"
        inline-prompt
        style="--el-switch-on-color: #13ce66; --el-switch-off-color: #ff4949; margin-right: 15px;"
        @change="toggleSystemStatus"
      />
      <el-button v-if="isSuperAdmin" type="warning" @click="generateAuthCode">🔑 生成限时重审授权码</el-button>
      <el-button type="primary" plain @click="fetchData">↻ 强制同步全站数据</el-button>
    </div>
    
    <!-- 核心魔法：@tab-change="fetchData" 让管理员每次切标签页都会自动同步最新大榜 -->
    <el-tabs v-model="activeName" class="custom-tabs" @tab-change="fetchData">
      
      <!-- ==================== 标签页 1：全院综评总分排行榜 ==================== -->
      <el-tab-pane label="🏆 全班综评总分排行榜" name="first">
        <div style="margin-bottom: 15px; display: flex; justify-content: flex-end;">
          <el-button type="success" icon="Download" @click="exportOfficialExcel" size="large" effect="dark">
            📥 一键导出 Excel
          </el-button>
        </div>
        <el-alert 
          title="提示：系统已开启严格模式，只有被管理员【通过】的项目才会计入总分大榜！" 
          description="* 榜单分数仅供参考，请以学校官方系统最终核算分数为准。"
          type="success" 
          show-icon 
          class="alert-box"
        />
        <el-table :data="leaderboard" border stripe style="width: 100%;">
          <el-table-column type="index" label="排名" width="80" align="center" />
          <el-table-column prop="username" label="学号" width="150" align="center" />
          <el-table-column prop="real_name" label="姓名" width="150" align="center" />
          <el-table-column prop="total_score" label="综评总加分 (已通过核算)" align="center">
            <template #default="scope">
              <el-tag type="danger" size="large" effect="dark" class="score-tag">
                {{ scope.row.total_score }} 分
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ==================== 标签页 2：详细填报明细与佐证审核 ==================== -->
      <el-tab-pane label="🔍 详细填报明细与佐证审核" name="third">
        <div class="action-bar">
          <el-input 
            v-model="searchQuery" 
            placeholder="输入姓名或学号精确搜索..." 
            style="width: 300px;" 
            clearable 
            prefix-icon="Search" 
          />
        </div>

        <el-table :data="filteredRecords" border stripe style="width: 100%;">
          <el-table-column label="姓名" width="100" align="center">
            <template #default="scope">
              <span class="bold-text">{{ getRealName(scope.row.user_id) }}</span>
            </template>
          </el-table-column>
          
          <el-table-column label="申报项目" width="180">
            <template #default="scope">
              <span class="highlight-text">{{ getItemName(scope.row.item_id) }}</span>
            </template>
          </el-table-column>
          
          <!-- 时间追踪列 -->
          <el-table-column label="时间追踪" width="160" align="center">
            <template #default="scope">
              <div style="font-size: 12px; color: #909399; text-align: left;">
                <!-- 显示新系统的精准时间，如果没有就尝试从旧文件名里抢救时间 -->
                <div>⬆️提交: {{ scope.row.student_data?.submit_time || extractTimeFromUrl(scope.row.proof_url) }}</div>
                <div v-if="scope.row.status !== 'pending'" style="margin-top: 4px;">
                  ✔️审核: {{ scope.row.student_data?.audit_time || '早期记录无时间' }}
                </div>
              </div>
            </template>
          </el-table-column>
          
          <el-table-column label="填报参数详情">
            <template #default="scope">
              <span class="detail-text">{{ formatData(scope.row.student_data) }}</span>
            </template>
          </el-table-column>
          
          <el-table-column label="佐证材料" width="140" align="center">
            <template #default="scope">
              <el-link 
                type="primary" 
                :underline="false" 
                v-if="scope.row.proof_url"
                :href="'http://39.96.22.78:8000/' + scope.row.proof_url" 
                target="_blank" 
                icon="Download"
              >
                点击下载/预览
              </el-link>
              <span v-else class="empty-text">未提交材料</span>
            </template>
          </el-table-column>
          
          <el-table-column label="系统分数与操作" width="180" align="center">
            <template #default="scope">
              <!-- 初审中：使用 flex 布局加上 gap，让按钮完美隔开 -->
              <div v-if="scope.row.status === 'pending'" style="display: flex; justify-content: center; gap: 10px;">
                <el-button size="small" type="primary" style="margin: 0;" @click="adminModifyScore(scope.row)">
                  改分并过
                </el-button>
                <el-button size="small" type="danger" style="margin: 0;" @click="adminUpdateStatus(scope.row.id, 'rejected')">
                  驳回材料
                </el-button>
              </div>

              <!-- 已审核状态：显示标签 + 撤回按钮 -->
              <div v-else style="display: flex; flex-direction: column; align-items: center; gap: 8px;">
                <el-tag :type="scope.row.status === 'approved' ? 'success' : 'danger'" effect="dark">
                  {{ scope.row.status === 'approved' ? '已通过' : '已驳回' }}
                </el-tag>
                
                <el-button size="small" type="warning" plain @click="reAuditRecord(scope.row)" style="margin: 0;">
                  🔄 撤回重审
                </el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ==================== 标签页 3：评价细则模块管理 ==================== -->
      <el-tab-pane label="📝 评价细则模块管理" name="fourth">
        <div class="action-bar">
          <el-button type="primary" icon="Plus" @click="openAddItemDialog">新增评价细则模块</el-button>
        </div>
        
        <el-table :data="items" border stripe style="width: 100%;">
          <el-table-column prop="category" label="所属大类" width="180" />
          <el-table-column prop="name" label="具体项目名称" />
          <el-table-column label="规则类型" width="150">
            <template #default="scope">
              <el-tag v-if="scope.row.input_type === 'select'" type="info">下拉选项</el-tag>
              <el-tag v-else-if="scope.row.input_type === 'manual'" type="warning">自评分</el-tag>
              <el-tag v-else type="danger">高级加权矩阵</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="底层算分 JSON (系统级)">
            <template #default="scope">
              <span class="json-text">{{ JSON.stringify(scope.row.config) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="250" align="center">
            <template #default="scope">
              <el-button size="small" type="primary" icon="Edit" @click="editItem(scope.row)">修改</el-button>
              <el-button size="small" type="success" plain @click="viewItemScores(scope.row)">排名</el-button>
              <el-button size="small" type="danger" icon="Delete" @click="deleteItem(scope.row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- ==================== 标签页 5：超级管理员专属工作量大榜 ==================== -->
      <el-tab-pane label="👑 审核工作量大榜" name="fifth">
        <el-table :data="adminLeaderboard" border stripe style="width: 100%;">
          <el-table-column type="index" label="排名" width="100" align="center" />
          <el-table-column prop="real_name" label="管理员姓名" align="center" />
          <el-table-column prop="audit_count" label="已审核份数 (含通过与驳回)" align="center">
            <template #default="scope">
              <el-tag size="large" type="warning" effect="dark">{{ scope.row.audit_count }} 份</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane> 

      <!-- ==================== 标签页 4：账号管理与重置 ==================== -->
      <el-tab-pane label="👥 账号管理与批量导入" name="second">
        <div class="action-bar flex-bar">
          <el-button type="primary" @click="dialogVisible = true" icon="User">开通单人账号</el-button>
          <el-button type="info" plain @click="downloadTemplate" icon="Download">下载 Excel 模板</el-button>
          <el-upload
            action=""
            :auto-upload="false"
            :show-file-list="false"
            :on-change="handleExcelUpload"
            accept=".xlsx, .xls, .csv"
          >
            <el-button type="success" icon="Upload">批量导入账号 (Excel)</el-button>
          </el-upload>
        </div>
        
        <el-table :data="users" border stripe style="width: 100%;">
          <el-table-column prop="username" label="学号" width="200" align="center" />
          <el-table-column prop="real_name" label="真实姓名" width="200" align="center" />
          <el-table-column label="管理员操作" align="center">
            <template #default="scope">
              <el-button size="small" type="warning" @click="resetPwd(scope.row.username)">强制重置该学生密码</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 弹窗 1：傻瓜式规则配置弹窗 -->
    <el-dialog v-model="itemDialogVisible" :title="isEditingItem ? '修改评价细则' : '新增评价细则'" width="650px">
      <!-- (表单内容与原代码完全一致，保持原样) -->
      <el-form label-width="120px">
        <el-form-item label="所属大类"><el-input v-model="newItem.category" placeholder="如：（二）科学文化素质" /></el-form-item>
        <el-form-item label="项目名称"><el-input v-model="newItem.name" placeholder="如：高水平学术论文" /></el-form-item>
        <el-form-item label="评判方式">
          <el-select v-model="newItem.input_type" style="width: 100%;">
            <el-option label="方式一：设置几个固定选项让学生选" value="select" />
            <el-option label="方式二：让学生自己填分数" value="manual" />
            <el-option label="方式三：高级矩阵计算 (基础分 × 级别系数 × 排位系数)" value="matrix" />
          </el-select>
        </el-form-item>

        <div v-if="newItem.input_type === 'select'" class="config-box">
          <div class="config-title">请配置可供选择的选项及对应分数：</div>
          <div v-for="(opt, idx) in buildSelectOpts" :key="idx" class="config-row">
            <el-input v-model="opt.label" placeholder="选项名称，如：一等奖" />
            <el-input-number v-model="opt.score" placeholder="分数" />
            <el-button type="danger" icon="Delete" circle @click="buildSelectOpts.splice(idx, 1)" />
          </div>
          <el-button type="primary" plain size="small" @click="buildSelectOpts.push({label:'', score: 0})">+ 添加一个选项</el-button>
        </div>

        <div v-if="newItem.input_type === 'manual'" class="config-box">
          <el-form-item label="允许填写的最高分"><el-input-number v-model="buildManualMax" /></el-form-item>
        </div>

        <div v-if="newItem.input_type === 'matrix'" class="config-box matrix-box">
          <div class="matrix-title base-color">① 设置奖项/分区基础分：</div>
          <div v-for="(item, idx) in buildMatrixBases" :key="'base'+idx" class="config-row">
            <el-input v-model="item.label" placeholder="如：一等奖 / 一区" />
            <el-input-number v-model="item.score" placeholder="分数" />
            <el-button type="danger" icon="Delete" circle @click="buildMatrixBases.splice(idx, 1)" />
          </div>
          <el-button type="primary" plain size="small" class="add-btn" @click="buildMatrixBases.push({label:'', score: 0})">+ 添加奖项</el-button>

          <div class="matrix-title level-color">② 设置级别系数 (做乘法)：</div>
          <div v-for="(item, idx) in buildMatrixLevels" :key="'level'+idx" class="config-row">
            <el-input v-model="item.label" placeholder="如：国家级 / 省级" />
            <el-input-number v-model="item.coeff" :step="0.1" placeholder="系数(如1.0)" />
            <el-button type="danger" icon="Delete" circle @click="buildMatrixLevels.splice(idx, 1)" />
          </div>
          <el-button type="primary" plain size="small" class="add-btn" @click="buildMatrixLevels.push({label:'', coeff: 1})">+ 添加级别</el-button>

          <div class="matrix-title rank-color">③ 设置排位系数 (做乘法)：</div>
          <div v-for="(item, idx) in buildMatrixRanks" :key="'rank'+idx" class="config-row">
            <el-input v-model="item.label" placeholder="如：1 / 2 / 6+" />
            <el-input-number v-model="item.coeff" :step="0.1" placeholder="系数(如0.6)" />
            <el-button type="danger" icon="Delete" circle @click="buildMatrixRanks.splice(idx, 1)" />
          </div>
          <el-button type="primary" plain size="small" @click="buildMatrixRanks.push({label:'', coeff: 1})">+ 添加排位</el-button>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="itemDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createItem">{{ isEditingItem ? '保存修改并发布' : '生成并发布规则' }}</el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 2：创建单人账号弹窗 -->
    <el-dialog v-model="dialogVisible" title="为学生开通新账号" width="400px">
      <el-form-item label="账号角色"><el-switch v-model="newUser.is_admin" active-text="设为审核管理员" inactive-text="普通学生" /></el-form-item>
      <el-form label-width="80px">
        <el-form-item label="学号"><el-input v-model="newUser.username" placeholder="请输入学号" /></el-form-item>
        <el-form-item label="真实姓名"><el-input v-model="newUser.real_name" placeholder="请输入姓名" /></el-form-item>
        <el-form-item label="初始密码"><el-input v-model="newUser.password" placeholder="默认初始密码为123" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createUser">确认开通</el-button>
      </template>
    </el-dialog>

    <!-- 单项得分大榜弹窗 -->
    <el-dialog v-model="itemScoresVisible" :title="'🏆 单项得分排名 - ' + currentItemName" width="650px">
      <el-table :data="currentItemScores" border stripe style="width: 100%;">
        <el-table-column type="index" label="单项排名" width="100" align="center" />
        <el-table-column label="学生姓名" width="150" align="center">
          <template #default="scope"><span class="bold-text">{{ getRealName(scope.row.user_id) }}</span></template>
        </el-table-column>
        <el-table-column label="学号" prop="user_id" width="150" align="center" />
        <el-table-column label="该项最终得分" align="center">
          <template #default="scope">
            <el-tag v-if="scope.row.status === 'approved'" type="success" size="large" effect="dark">{{ scope.row.calculated_score }} 分</el-tag>
            <el-tag v-else-if="scope.row.status === 'pending'" type="warning">初审中 (暂未计分)</el-tag>
            <el-tag v-else type="danger">已被驳回</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
// 【非常重要】：所有的 import 必须放在代码的最上方！
import { ref, onMounted, computed, onUnmounted } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as XLSX from 'xlsx'

// ================= 状态变量定义 =================
const isSystemOpen = ref(true)
const activeName = ref('first')
const adminLeaderboard = ref([])
const leaderboard = ref([])
const allRecords = ref([])
const users = ref([])
const items = ref([])
const dialogVisible = ref(false)
const itemDialogVisible = ref(false)
const searchQuery = ref('')
const isSuperAdmin = computed(() => localStorage.getItem('username') === 'admin')

const newUser = ref({ username: '', real_name: '', password: '123', is_admin: false })
const newItem = ref({ category: '', name: '', input_type: 'select' })
const buildSelectOpts = ref([{ label: '符合标准', score: 5 }, { label: '未参加', score: 0 }])
const buildManualMax = ref(5)
const buildMatrixBases = ref([{ label: '一等奖', score: 20 }, { label: '二等奖', score: 15 }])
const buildMatrixLevels = ref([{ label: '国家级', coeff: 1 }, { label: '省级', coeff: 0.5 }])
const buildMatrixRanks = ref([{ label: '1', coeff: 1 }, { label: '2', coeff: 0.6 }])
const isEditingItem = ref(false)
const currentEditItemId = ref(null)
const itemScoresVisible = ref(false)
const currentItemName = ref('')
const currentItemScores = ref([])

// ================= 核心请求方法 =================
const fetchSystemStatus = async () => {
  try {
    const res = await axios.get('http://39.96.22.78:8000/system_status')
    isSystemOpen.value = res.data.is_open
  } catch (error) {}
}

const toggleSystemStatus = async (val) => {
  const currentUser = localStorage.getItem('username') || 'admin'
  try {
    await axios.post('http://39.96.22.78:8000/system_status', { is_open: val, current_user: currentUser })
    ElMessage.success(val ? '大门已打开，学生可以继续填报！' : '大门已焊死，全站停止提交！')
  } catch (error) {
    isSystemOpen.value = !val 
    ElMessage.error('操作失败')
  }
}

const fetchData = async () => {
  try {
    const resLeaderboard = await axios.get('http://39.96.22.78:8000/leaderboard')
    leaderboard.value = resLeaderboard.data
    const resUsers = await axios.get('http://39.96.22.78:8000/users')
    users.value = resUsers.data
    const resItems = await axios.get('http://39.96.22.78:8000/items/')
    items.value = resItems.data
    const resRecords = await axios.get('http://39.96.22.78:8000/records/all')
    allRecords.value = resRecords.data
    const resAdmin = await axios.get('http://39.96.22.78:8000/admin_leaderboard')
    adminLeaderboard.value = resAdmin.data
  } catch (error) {
    ElMessage.error('获取数据失败，请确保后端服务正常运行')
  }
}

// ================= 生命周期 (整合所有挂载动作) =================
let timer = null
onMounted(() => {
  fetchSystemStatus()
  fetchData()
  timer = setInterval(() => {
    fetchData()
  }, 3000)
})

onUnmounted(() => {
  clearInterval(timer)
})

// ================= 功能函数 =================
const filteredRecords = computed(() => {
  if (!searchQuery.value) return allRecords.value
  return allRecords.value.filter(record => {
    const sName = getRealName(record.user_id)
    return sName.includes(searchQuery.value) || record.user_id.includes(searchQuery.value)
  })
})

const getRealName = (username) => {
  const u = users.value.find(user => user.username === username)
  return u ? u.real_name : username 
}

const getItemName = (id) => { 
  const item = items.value.find(i => i.id === id)
  return item ? item.name : '未知项目' 
}

const formatData = (data) => { 
  if (!data || Object.keys(data).length === 0) return '无'
  const displayData = { ...data }
  delete displayData.audited_by
  delete displayData.reject_reason
  return Object.values(displayData).join(' - ') 
}

const exportOfficialExcel = () => {
  window.open('http://39.96.22.78:8000/export_excel', '_blank')
}

const extractTimeFromUrl = (url) => {
  if (!url) return '未知'
  const match = url.match(/_(\d{10})\./) 
  if (match && match[1]) {
    const date = new Date(parseInt(match[1]) * 1000)
    return `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
  }
  return '系统自动生成'
}

const generateAuthCode = () => {
  ElMessageBox.prompt('请输入授权码的有效存活时长（单位：秒）：', '生成临时授权码', {
    inputValue: '60', 
    confirmButtonText: '立即生成',
    inputPattern: /^[1-9]\d*$/,
    inputErrorMessage: '请输入大于0的整数时间'
  }).then(async ({ value }) => {
    try {
      const res = await axios.post('http://39.96.22.78:8000/generate_auth_code', { expires_in: parseInt(value) })
      ElMessageBox.alert(
        `<div style="text-align: center;">
           <p style="font-size: 14px;">请将此授权码复制发给需要改分的普通管理员：</p>
           <h1 style="color: #F56C6C; letter-spacing: 4px; margin: 15px 0;">${res.data.code}</h1>
           <p style="color: #E6A23C; font-weight: bold;">此口令将在 ${value} 秒后自动销毁，且仅限一次性使用！</p>
         </div>`, 
         '口令生成成功', { dangerouslyUseHTMLString: true }
      )
    } catch (error) { ElMessage.error('生成失败！网络或服务器异常') }
  }).catch(() => {})
}

const reAuditRecord = (row) => {
  const currentUser = localStorage.getItem('username') || 'admin'
  const doRevert = async (authCode = null) => {
    ElMessageBox.confirm(
      '确定要将该记录打回“初审中”状态吗？撤回后，你可以重新进行打分或驳回操作。',
      '撤回重审确认',
      { confirmButtonText: '确认撤回', cancelButtonText: '取消', type: 'warning' }
    ).then(async () => {
      try {
        await axios.put(`http://39.96.22.78:8000/records/${row.id}/admin_update`, {
          calculated_score: 0, 
          status: 'pending',
          audited_by: currentUser,
          auth_code: authCode, 
          current_user: currentUser
        })
        ElMessage.success('已成功撤回到“初审中”状态！')
        fetchData()
      } catch (error) { 
        ElMessage.error(error.response?.data?.detail || '操作失败') 
      }
    }).catch(() => {})
  }

  if (currentUser !== 'admin') {
    ElMessageBox.prompt('撤回已审核记录，必须提供由超级管理员动态下发的 6 位授权码：', '安全验证', {
      confirmButtonText: '校验口令并撤回',
      inputValidator: (val) => val ? true : '口令不能为空！'
    }).then(({ value: authCode }) => {
      doRevert(authCode)
    }).catch(() => {})
  } else {
    doRevert(null)
  }
}

const deleteItem = (itemId) => {
  ElMessageBox.confirm('删除该细则后，学生端将不再显示该模块，且会清空所有学生已填报该项的数据，是否确认？', '危险操作警告', {
    confirmButtonText: '确认删除',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await axios.delete(`http://39.96.22.78:8000/items/${itemId}`)
      ElMessage.success('细则模块已成功删除！')
      fetchData()
    } catch (error) {
      ElMessage.error('删除失败，请检查网络或后端服务')
    }
  }).catch(() => {})
}

const openAddItemDialog = () => {
  isEditingItem.value = false
  currentEditItemId.value = null
  newItem.value = { category: '', name: '', input_type: 'select' }
  buildSelectOpts.value = [{ label: '符合标准', score: 5 }, { label: '未参加', score: 0 }]
  buildManualMax.value = 5
  buildMatrixBases.value = [{ label: '一等奖', score: 20 }, { label: '二等奖', score: 15 }]
  buildMatrixLevels.value = [{ label: '国家级', coeff: 1 }, { label: '省级', coeff: 0.5 }]
  buildMatrixRanks.value = [{ label: '1', coeff: 1 }, { label: '2', coeff: 0.6 }]
  itemDialogVisible.value = true
}

const editItem = (row) => {
  isEditingItem.value = true
  currentEditItemId.value = row.id
  newItem.value = { category: row.category, name: row.name, input_type: row.input_type }
  
  if (row.input_type === 'select') {
    buildSelectOpts.value = row.config.options ? JSON.parse(JSON.stringify(row.config.options)) : []
  } else if (row.input_type === 'manual') {
    buildManualMax.value = row.config.max_score || 5
  } else if (row.input_type === 'matrix') {
    buildMatrixBases.value = Object.entries(row.config.base_scores || {}).map(([k, v]) => ({label: k, score: v}))
    buildMatrixLevels.value = Object.entries(row.config.level_coeffs || {}).map(([k, v]) => ({label: k, coeff: v}))
    buildMatrixRanks.value = Object.entries(row.config.rank_coeffs || {}).map(([k, v]) => ({label: k, coeff: v}))
  }
  itemDialogVisible.value = true
}

const viewItemScores = (item) => {
  currentItemName.value = item.name
  let records = allRecords.value.filter(r => r.item_id === item.id)
  records.sort((a, b) => {
    const scoreA = a.status === 'approved' ? a.calculated_score : -1
    const scoreB = b.status === 'approved' ? b.calculated_score : -1
    return scoreB - scoreA
  })
  currentItemScores.value = records
  itemScoresVisible.value = true 
}

const adminModifyScore = (row) => {
  const currentUser = localStorage.getItem('username') || 'admin'
  ElMessageBox.prompt(`当前初审得分为 ${row.calculated_score}，请输入最终分数：`, '改分并通过', {
    inputValue: row.calculated_score.toString(),
    inputPattern: /^[0-9]+(\.[0-9]+)?$/, 
    confirmButtonText: '确认修改并判定通过'
  }).then(async ({ value }) => {
    try {
      await axios.put(`http://39.96.22.78:8000/records/${row.id}/admin_update`, {
        calculated_score: parseFloat(value), status: 'approved', audited_by: currentUser
      })
      ElMessage.success('已审核通过！')
      fetchData()
    } catch (error) { ElMessage.error('操作失败') }
  }).catch(() => {})
}

const adminUpdateStatus = (recordId, newStatus) => {
  const currentUser = localStorage.getItem('username') || 'admin'
  ElMessageBox.prompt('请输入驳回理由，学生端将看到此原因：', '驳回确认', {
    confirmButtonText: '确认驳回',
    cancelButtonText: '取消',
    inputValidator: (value) => value ? true : '理由不能为空'
  }).then(async ({ value }) => {
    try {
      await axios.put(`http://39.96.22.78:8000/records/${recordId}/admin_update`, { 
        calculated_score: 0, status: newStatus, reject_reason: value, audited_by: currentUser
      })
      ElMessage.warning('材料已驳回！')
      fetchData()
    } catch (error) { ElMessage.error('操作失败') }
  }).catch(() => {})
}

const createItem = async () => {
  if (!newItem.value.category || !newItem.value.name) return ElMessage.warning('模块大类和具体名称不能为空')
  
  let finalConfig = {}
  if (newItem.value.input_type === 'select') {
    const validOpts = buildSelectOpts.value.filter(opt => opt.label.trim() !== '')
    if (validOpts.length === 0) return ElMessage.warning('至少需要填写一个选项')
    finalConfig = { options: validOpts }
  } else if (newItem.value.input_type === 'manual') {
    finalConfig = { max_score: buildManualMax.value, min_score: 0, step: 0.5 }
  } else if (newItem.value.input_type === 'matrix') {
    const base_scores = {}
    buildMatrixBases.value.forEach(opt => { if (opt.label.trim()) base_scores[opt.label.trim()] = opt.score })
    const level_coeffs = {}
    buildMatrixLevels.value.forEach(opt => { if (opt.label.trim()) level_coeffs[opt.label.trim()] = opt.coeff })
    const rank_coeffs = {}
    buildMatrixRanks.value.forEach(opt => { if (opt.label.trim()) rank_coeffs[opt.label.trim()] = opt.coeff })
    finalConfig = { base_scores, level_coeffs, rank_coeffs }
  }

  try {
    if (isEditingItem.value) {
      await axios.put(`http://39.96.22.78:8000/items/${currentEditItemId.value}`, { category: newItem.value.category, name: newItem.value.name, input_type: newItem.value.input_type, config: finalConfig })
      ElMessage.success('模块配置修改成功！')
    } else {
      await axios.post('http://39.96.22.78:8000/items/', { category: newItem.value.category, name: newItem.value.name, input_type: newItem.value.input_type, config: finalConfig })
      ElMessage.success('新模块注入成功！')
    }
    itemDialogVisible.value = false
    fetchData()
  } catch (error) { ElMessage.error('操作模块失败') }
}

const createUser = async () => {
  if (!newUser.value.username || !newUser.value.real_name) return ElMessage.warning('学号和姓名不能为空')
  try { 
    await axios.post('http://39.96.22.78:8000/users', newUser.value)
    ElMessage.success('账号开通成功')
    dialogVisible.value = false
    fetchData() 
  } catch (error) { ElMessage.error('开通失败，学号可能已存在') }
}

const resetPwd = (username) => {
  ElMessageBox.prompt(`请输入为 ${username} 设置的新密码`, '强制改密', {
    confirmButtonText: '确认修改',
    cancelButtonText: '取消'
  }).then(async ({ value }) => {
    if (!value) return ElMessage.warning('密码不能为空')
    try { 
      await axios.put(`http://39.96.22.78:8000/users/${username}/password`, { new_password: value })
      ElMessage.success(`已成功将 ${username} 的密码重置！`) 
    } catch (error) { ElMessage.error('密码重置失败') }
  }).catch(() => {})
}

const downloadTemplate = () => {
  const ws = XLSX.utils.json_to_sheet([{ '学号': '2501', '姓名': 'ceshi', '初始密码': '123456' }])
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '账号导入模板')
  XLSX.writeFile(wb, '学生账号导入模板.xlsx')
}

const handleExcelUpload = (file) => {
  const reader = new FileReader()
  reader.onload = async (e) => {
    try {
      const data = new Uint8Array(e.target.result)
      const workbook = XLSX.read(data, { type: 'array' })
      const firstSheet = workbook.Sheets[workbook.SheetNames[0]]
      const jsonData = XLSX.utils.sheet_to_json(firstSheet)

      const usersToImport = jsonData.map(row => ({
        username: String(row['学号'] || row.username),
        real_name: String(row['姓名'] || row.real_name),
        password: String(row['初始密码'] || row.password || '123'),
        is_admin: false
      })).filter(u => u.username !== 'undefined' && u.real_name !== 'undefined')

      if (usersToImport.length === 0) return ElMessage.warning('未读取到有效数据，请确保表头包含“学号”和“姓名”')

      const res = await axios.post('http://39.96.22.78:8000/users/bulk', usersToImport)
      ElMessage.success(res.data.msg)
      fetchData()
    } catch (error) {
      ElMessage.error('解析或导入失败，请检查文件格式是否正确')
    }
  }
  reader.readAsArrayBuffer(file.raw)
}
</script>

<style scoped>
/* ==================== 样式区恢复 ==================== */
.admin-container { padding: 10px; }
.custom-tabs { background-color: #fff; padding: 20px; border-radius: 8px; }
.alert-box { margin: 15px 0; }
.action-bar { margin: 15px 0; }
.flex-bar { display: flex; gap: 15px; align-items: center; }
.score-tag { font-weight: bold; font-size: 16px; }
.bold-text { font-weight: bold; }
.highlight-text { color: #409EFF; font-weight: bold; }
.detail-text { color: #606266; }
.empty-text { color: #909399; font-size: 12px; }
.json-text { font-size: 12px; color: #909399; }
.action-cell { display: flex; align-items: center; justify-content: space-around; }
.btn-group { display: flex; gap: 10px; }
.config-box { background: #f5f7fa; padding: 15px; border-radius: 4px; }
.matrix-box { max-height: 400px; overflow-y: auto; }
.config-title { margin-bottom: 10px; color: #909399; }
.config-row { display: flex; gap: 10px; margin-bottom: 10px; }
.add-btn { margin-bottom: 20px; }
.matrix-title { margin-bottom: 10px; font-weight: bold; }
.base-color { color: #409EFF; }
.level-color { color: #67C23A; }
.rank-color { color: #E6A23C; }
</style>