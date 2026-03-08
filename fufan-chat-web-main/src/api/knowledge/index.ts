import { rawRequest } from "@/utils/service";
import type * as Knowledge from "./types/knowledge";

export function getKnowledgeListApi(userId: string) {
    return rawRequest<Knowledge.KnowledgeBasesResponseData>({
        url: `/knowledge-bases/${userId}`,
        method: "get"
    });
}
