<template>
  <el-alert
      v-if="!isSystemOpen"
      title="🚨 系统填报已结束！当前页面仅供查看与核对分数，无法进行任何提交或修改操作。"
      type="error"
      show-icon
      :closable="false"
      style="margin-bottom: 15px;"
    />
  <el-tabs v-model="activeName">
    <el-tab-pane label="📚 我的填报记录" name="first">
      <el-table :data="myRecords" border stripe style="width: 100%; margin-top: 15px;">
        <el-table-column label="申报项目名称" width="220">
          <template #default="scope"><span style="font-weight: bold; color: #409EFF;">{{ getItemName(scope.row.item_id) }}</span></template>
        </el-table-column>
        <el-table-column label="填报详情说明">
          <template #default="scope"><span style="color: #606266;">{{ formatData(scope.row.student_data) }}</span></template>
        </el-table-column>
        <el-table-column prop="calculated_score" label="预计加分" width="120" align="center">
           <template #default="scope"><el-tag type="primary" size="large" effect="dark">{{ scope.row.calculated_score }} 分</el-tag></template>
        </el-table-column>
        <el-table-column label="审核状态" width="120" align="center">
          <template #default="scope">
            <el-tag :type="scope.row.status === 'approved' ? 'success' : (scope.row.status === 'rejected' ? 'danger' : 'warning')">
              {{ scope.row.status === 'approved' ? '已通过' : (scope.row.status === 'rejected' ? '被驳回' : '审核中') }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-tab-pane>

    <el-tab-pane label="🔒 修改我的密码" name="second">
      <el-form label-width="100px" style="width: 400px; margin-top: 20px;">
        <el-form-item label="输入新密码"><el-input v-model="newPassword" type="password" placeholder="请输入你要设置的新密码"></el-input></el-form-item>
        <el-button type="primary" @click="changeMyPwd" style="margin-left: 100px;">保存新密码</el-button>
      </el-form>
    </el-tab-pane>
  </el-tabs>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const activeName = ref('first')
const myRecords = ref([])
const items = ref([])
const newPassword = ref('')
const username = localStorage.getItem('username')

// 【新增】：定义系统开关状态，默认开启
const isSystemOpen = ref(true)

onMounted(async () => {
  // 【新增】：一进页面就向后端查询当前大门是开着还是关着
  try {
    const resStatus = await axios.get('http://39.96.22.78:8000/system_status')
    isSystemOpen.value = resStatus.data.is_open
  } catch (error) {
    console.error('获取系统状态失败')
  }

  // 获取细则和个人数据（已修复原代码少冒号的 Bug！）
  items.value = (await axios.get('http://39.96.22.78:8000/items/')).data
  myRecords.value = (await axios.get(`http://39.96.22.78:8000/records/my/${username}`)).data
})

const getItemName = (id) => { const item = items.value.find(i => i.id === id); return item ? item.name : '未知项目' }
const formatData = (data) => { if (!data || Object.keys(data).length === 0) return '无'; return Object.values(data).join(' - ') }

const changeMyPwd = async () => {
  if(!newPassword.value) return ElMessage.warning('密码不能为空')
  await axios.put(`http://39.96.22.78:8000/users/${username}/password`, { new_password: newPassword.value })
  ElMessage.success('密码修改成功，下次登录请使用新密码！')
  newPassword.value = ''
}
</script>