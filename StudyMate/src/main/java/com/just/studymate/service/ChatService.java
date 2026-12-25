package com.just.studymate.service;

import com.just.studymate.pojo.dto.ChatSendDTO;
import com.just.studymate.pojo.vo.ChatMessageVO;
import com.just.studymate.pojo.vo.ChatSendVO;
import com.just.studymate.pojo.vo.ModelOptionsVO;
import com.just.studymate.pojo.vo.SessionVO;
import com.just.studymate.result.PageResult;

import java.util.List;

public interface ChatService {

    ChatSendVO send(ChatSendDTO chatSendDTO);

    /** 提问界面可切换的模型清单（默认模型 + 可选项）。 */
    ModelOptionsVO listModels();

    PageResult<SessionVO> listSessions(Integer page, Integer pageSize);

    List<ChatMessageVO> getMessages(Long sessionId);

    void deleteSession(Long sessionId);

    void renameSession(Long sessionId, String title);
}
