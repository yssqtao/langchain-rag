import axios, { type AxiosInstance, type AxiosRequestConfig } from "axios";
import { useUserStoreHook } from "@/store/modules/user";
import { ElMessage } from "element-plus";
import { get, merge } from "lodash-es";
import { getToken } from "./cache/cookies";

function logout() {
    useUserStoreHook().logout();
    location.reload();
}

function createService() {
    const service = axios.create();
    service.interceptors.request.use(
        (config) => config,
        (error) => Promise.reject(error)
    );
    service.interceptors.response.use(
        (response) => {
            const apiData = response.data;
            const responseType = response.request?.responseType;
            if (responseType === "blob" || responseType === "arraybuffer") return apiData;
            const code = apiData.status;
            if (code === undefined) {
                ElMessage.error("非本系统的接口");
                return Promise.reject(new Error("非本系统的接口"));
            }
            switch (code) {
                case 0:
                case 200:
                    return apiData;
                default:
                    ElMessage.error(apiData.message || "Error");
                    return Promise.reject(new Error(apiData.message || "Error"));
            }
        },
        (error) => {
            const status = get(error, "response.status");
            switch (status) {
                case 400:
                    error.message = "请求错误";
                    break;
                case 401:
                    logout();
                    break;
                case 403:
                    error.message = "拒绝访问";
                    break;
                case 404:
                    error.message = "请求地址出错";
                    break;
                case 408:
                    error.message = "请求超时";
                    break;
                case 500:
                    error.message = "服务器内部错误";
                    break;
                case 501:
                    error.message = "服务未实现";
                    break;
                case 502:
                    error.message = "网关错误";
                    break;
                case 503:
                    error.message = "服务不可用";
                    break;
                case 504:
                    error.message = "网关超时";
                    break;
                case 505:
                    error.message = "HTTP 版本不受支持";
                    break;
                default:
                    break;
            }
            ElMessage.error(error.message);
            return Promise.reject(error);
        }
    );
    return service;
}

function createConfig(baseURL: string) {
    return (config: AxiosRequestConfig) => {
        const token = getToken();
        return merge(
            {
                headers: {
                    Authorization: token ? `Bearer ${token}` : undefined,
                    "Content-Type": "application/json"
                },
                timeout: 5000,
                baseURL,
                data: {}
            },
            config
        );
    };
}

function createRequest(service: AxiosInstance, baseURL: string) {
    const create = createConfig(baseURL);
    return function <T>(config: AxiosRequestConfig): Promise<T> {
        return service(create(config));
    };
}

function createRawRequest(service: AxiosInstance, baseURL: string) {
    const create = createConfig(baseURL);
    return async function <T>(config: AxiosRequestConfig): Promise<T> {
        const response = await service.request<T>({
            ...create(config),
            transformResponse: [(data) => JSON.parse(data)]
        });
        return response.data;
    };
}

const service = createService();
export const requestV1 = createRequest(service, import.meta.env.VITE_BASE_API);
export const request = createRequest(service, import.meta.env.VITE_CHAT_BASE_API);
export const rawRequest = createRawRequest(service, import.meta.env.VITE_CHAT_BASE_API);
