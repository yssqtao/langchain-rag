import { ref } from "vue"
import store from "@/store"
import { defineStore } from "pinia"
import { useTagsViewStore } from "./tags-view"
import { useSettingsStore } from "./settings"
import { getToken, removeToken, setToken } from "@/utils/cache/cookies"
import { resetRouter } from "@/router"
import { usersLogin, usersRegister } from "@/api/users"
import { type UsersLoginRequestData, UsersRegisterRequestData } from "@/api/users/types/users"
import routeSettings from "@/config/route"

export const useUserStore = defineStore("user", () => {
  const token = ref<string>(getToken() || "")
  const roles = ref<string[]>([])
  const username = ref<string>("")
  const photo = ref<string>("https://sfile.chatglm.cn/activeimg/bdms/66135a5a1bfb5b0037b2bd52")

  const tagsViewStore = useTagsViewStore()
  const settingsStore = useSettingsStore()

  const login = async (userInfo: UsersLoginRequestData) => {
    const data = await usersLogin(userInfo)
    username.value = data.username
    token.value = data.id
    setToken(data.id)
  }

  const register = async ({ username: registerUsername, password }: UsersRegisterRequestData) => {
    const data = await usersRegister({ username: registerUsername, password })
    token.value = data.id
    username.value = data.username
    setToken(data.id)
  }

  const getInfo = async () => {
    roles.value = routeSettings.defaultRoles
  }

  const changeRoles = async (role: string) => {
    const newToken = "token-" + role
    token.value = newToken
    setToken(newToken)
    window.location.reload()
  }

  const logout = () => {
    removeToken()
    token.value = ""
    roles.value = []
    username.value = ""
    resetRouter()
    resetTagsView()
  }

  const resetToken = () => {
    removeToken()
    token.value = ""
    roles.value = []
    username.value = ""
  }

  const resetTagsView = () => {
    if (!settingsStore.cacheTagsView) {
      tagsViewStore.delAllVisitedViews()
      tagsViewStore.delAllCachedViews()
    }
  }

  return { token, roles, username, photo, login, getInfo, register, changeRoles, logout, resetToken }
})

export function useUserStoreHook() {
  return useUserStore(store)
}
