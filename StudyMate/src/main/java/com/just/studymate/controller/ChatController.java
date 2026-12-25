package com.just.studymate.controller;

import com.just.studymate.pojo.dto.DocQaDTO;
import com.just.studymate.pojo.dto.ChatSendDTO;
import com.just.studymate.pojo.vo.ChatMessageVO;
import com.just.studymate.pojo.vo.ChatSendVO;
import com.just.studymate.pojo.vo.ModelOptionsVO;
import com.just.studymate.pojo.vo.SessionVO;
import com.just.studymate.result.PageResult;
import com.just.studymate.result.Result;
import com.just.studymate.service.ChatService;
import com.just.studymate.service.DocService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/chat")
@Slf4j
public class ChatController {

    @Autowired
    private ChatService chatService;
    @Autowired
    private DocService docService;

    @PostMapping("/send")
    public Result<ChatSendVO> send(@RequestBody ChatSendDTO chatSendDTO) {
        log.info("用户提问：{}", chatSendDTO);
        // 统一问答入口：选了资料就自动走资料增强（RAG）链路；未选资料走普通智能问答。
        // /api/docs/qa 继续保留以兼容旧客户端与已有接口文档。
        if (chatSendDTO != null && chatSendDTO.getDocIds() != null && !chatSendDTO.getDocIds().isEmpty()) {
            DocQaDTO qa = new DocQaDTO();
            qa.setSessionId(chatSendDTO.getSessionId());
            qa.setDocIds(chatSendDTO.getDocIds());
            qa.setQuestion(chatSendDTO.getContent());
            qa.setModel(chatSendDTO.getModel());
            return Result.success(docService.qaDoc(qa));
        }
        return Result.success(chatService.send(chatSendDTO));
    }

    /** 提问界面下拉框用的可选模型清单（默认模型 + 可切换项，由 Python 侧配置决定）。 */
    @GetMapping("/models")
    public Result<ModelOptionsVO> models() {
        return Result.success(chatService.listModels());
    }

    @GetMapping("/sessions")
    public Result<PageResult<SessionVO>> sessions(@RequestParam(defaultValue = "1") Integer page,
                                                  @RequestParam(defaultValue = "10") Integer pageSize) {
        return Result.success(chatService.listSessions(page, pageSize));
    }

    @GetMapping("/sessions/{sessionId}/messages")
    public Result<List<ChatMessageVO>> messages(@PathVariable Long sessionId) {
        return Result.success(chatService.getMessages(sessionId));
    }

    @DeleteMapping("/sessions/{sessionId}")
    public Result deleteSession(@PathVariable Long sessionId) {
        log.info("删除会话：sessionId={}", sessionId);
        chatService.deleteSession(sessionId);
        return Result.success();
    }

    @PutMapping("/sessions/{sessionId}")
    public Result renameSession(@PathVariable Long sessionId, @RequestBody Map<String, String> body) {
        log.info("会话重命名：sessionId={}", sessionId);
        chatService.renameSession(sessionId, body.get("title"));
        return Result.success();
    }
}
