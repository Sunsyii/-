package com.just.studymate.service.impl;

import com.github.pagehelper.PageHelper;
import com.github.pagehelper.PageInfo;
import com.just.studymate.client.AiClient;
import com.just.studymate.client.dto.AiChatData;
import com.just.studymate.client.dto.AiChatRequest;
import com.just.studymate.client.dto.AiMessage;
import com.just.studymate.client.dto.AiModelInfo;
import com.just.studymate.client.dto.AiModelsData;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.AiServiceException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.exception.BaseException;
import com.just.studymate.mapper.ChatMessageMapper;
import com.just.studymate.mapper.ChatSessionMapper;
import com.just.studymate.mapper.AnswerFeedbackMapper;
import com.just.studymate.mapper.KnowledgePointMapper;
import com.just.studymate.mapper.StudyRecordMapper;
import com.just.studymate.pojo.dto.ChatSendDTO;
import com.just.studymate.pojo.entity.ChatMessage;
import com.just.studymate.pojo.entity.ChatSession;
import com.just.studymate.pojo.entity.AnswerFeedback;
import com.just.studymate.pojo.entity.KnowledgePoint;
import com.just.studymate.pojo.entity.ModelSetting;
import com.just.studymate.pojo.entity.StudyRecord;
import com.just.studymate.pojo.vo.ChatMessageVO;
import com.just.studymate.pojo.vo.ChatSendVO;
import com.just.studymate.pojo.vo.FeedbackVO;
import com.just.studymate.pojo.vo.ModelOptionVO;
import com.just.studymate.pojo.vo.ModelOptionsVO;
import com.just.studymate.pojo.vo.SessionVO;
import com.just.studymate.result.PageResult;
import com.just.studymate.service.ChatService;
import com.just.studymate.service.ModelSettingService;
import com.just.studymate.utils.JsonUtil;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

@Service
@Slf4j
public class ChatServiceImpl implements ChatService {

    private static final int MAX_HISTORY = 20;

    @Autowired
    private AiClient aiClient;
    @Autowired
    private ChatSessionMapper chatSessionMapper;
    @Autowired
    private ChatMessageMapper chatMessageMapper;
    @Autowired
    private KnowledgePointMapper knowledgePointMapper;
    @Autowired
    private StudyRecordMapper studyRecordMapper;
    @Autowired
    private ModelSettingService modelSettingService;
    @Autowired
    private AnswerFeedbackMapper answerFeedbackMapper;

    @Override
    public ChatSendVO send(ChatSendDTO chatSendDTO) {
        Long userId = BaseContext.getCurrentId();
        if (chatSendDTO == null || !StringUtils.hasText(chatSendDTO.getContent()) || chatSendDTO.getContent().length() > 2000) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        ChatSession session = getOrCreateSession(userId, chatSendDTO.getSessionId(), chatSendDTO.getContent());
        ModelSetting target = modelSettingService.resolve(userId, chatSendDTO.getModel());

        ChatMessage userMessage = new ChatMessage();
        userMessage.setSessionId(session.getId());
        userMessage.setRole("user");
        userMessage.setContent(chatSendDTO.getContent());
        userMessage.setCreateTime(LocalDateTime.now());
        chatMessageMapper.insert(userMessage);

        AiChatData data = callChat(userId, session.getId(), chatSendDTO.getContent(), target);

        ChatMessage answerMessage = new ChatMessage();
        answerMessage.setSessionId(session.getId());
        answerMessage.setRole("assistant");
        answerMessage.setContent(data.getAnswer());
        answerMessage.setKnowledgePoints(JsonUtil.toJson(data.getKnowledgePoints()));
        answerMessage.setModel(data.getModel() != null ? data.getModel() : target.getModel());
        answerMessage.setCreateTime(LocalDateTime.now());
        chatMessageMapper.insert(answerMessage);
        chatSessionMapper.touch(session.getId());

        saveKnowledgePoints(userId, data.getKnowledgePoints());

        StudyRecord record = new StudyRecord();
        record.setUserId(userId);
        record.setRecordType("question");
        record.setRefId(session.getId());
        record.setTitle(truncate(chatSendDTO.getContent(), 20));
        record.setBrief(truncate(data.getAnswer(), 50));
        record.setCreateTime(LocalDateTime.now());
        studyRecordMapper.insert(record);

        ChatSendVO vo = new ChatSendVO();
        vo.setSessionId(session.getId());
        vo.setMessageId(answerMessage.getId());
        vo.setAnswer(data.getAnswer());
        vo.setKnowledgePoints(data.getKnowledgePoints());
        vo.setModel(answerMessage.getModel());
        vo.setCreateTime(answerMessage.getCreateTime());
        return vo;
    }

    @Override
    public PageResult<SessionVO> listSessions(Integer page, Integer pageSize) {
        page = page == null || page < 1 ? 1 : page;
        pageSize = pageSize == null || pageSize < 1 ? 10 : (pageSize > 50 ? 50 : pageSize);
        PageHelper.startPage(page, pageSize);
        List<SessionVO> list = chatSessionMapper.selectPage(BaseContext.getCurrentId());
        PageInfo<SessionVO> pageInfo = new PageInfo<>(list);
        return new PageResult<>(pageInfo.getTotal(), list);
    }

    @Override
    public List<ChatMessageVO> getMessages(Long sessionId) {
        ChatSession session = chatSessionMapper.getById(sessionId);
        if (session == null) {
            throw new BaseException(MessageConstant.SESSION_NOT_FOUND);
        }
        if (!session.getUserId().equals(BaseContext.getCurrentId())) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }

        List<ChatMessageVO> result = new ArrayList<>();
        for (ChatMessage message : chatMessageMapper.listBySessionAsc(sessionId)) {
            ChatMessageVO vo = new ChatMessageVO();
            vo.setMessageId(message.getId());
            vo.setRole(message.getRole());
            vo.setContent(message.getContent());
            vo.setSources(JsonUtil.parseSources(message.getSources()));
            vo.setKnowledgePoints(JsonUtil.parseStringList(message.getKnowledgePoints()));
            vo.setModel(message.getModel());
            vo.setConfidence(message.getConfidence());
            vo.setRefused(message.getRefused() != null && message.getRefused() == 1);
            vo.setQueryAnalysis(JsonUtil.parseMap(message.getQueryAnalysis()));
            AnswerFeedback feedback = answerFeedbackMapper.getByMessageAndUser(message.getId(), BaseContext.getCurrentId());
            if (feedback != null) {
                FeedbackVO fb = new FeedbackVO();
                fb.setId(feedback.getId());
                fb.setMessageId(feedback.getMessageId());
                fb.setUserId(feedback.getUserId());
                fb.setRating(feedback.getRating());
                fb.setReason(feedback.getReason());
                fb.setCorrection(feedback.getCorrection());
                fb.setStatus(feedback.getStatus());
                fb.setAdminNote(feedback.getAdminNote());
                fb.setCreateTime(feedback.getCreateTime());
                fb.setUpdateTime(feedback.getUpdateTime());
                vo.setFeedback(fb);
            }
            vo.setCreateTime(message.getCreateTime());
            result.add(vo);
        }
        return result;
    }

    @Override
    public void deleteSession(Long sessionId) {
        checkOwner(sessionId);
        chatMessageMapper.deleteBySession(sessionId);
        chatSessionMapper.deleteById(sessionId);
    }

    @Override
    public void renameSession(Long sessionId, String title) {
        if (!StringUtils.hasText(title) || title.length() > 50) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        checkOwner(sessionId);
        chatSessionMapper.updateTitle(sessionId, title);
    }

    private void checkOwner(Long sessionId) {
        ChatSession session = chatSessionMapper.getById(sessionId);
        if (session == null) {
            throw new BaseException(MessageConstant.SESSION_NOT_FOUND);
        }
        if (!session.getUserId().equals(BaseContext.getCurrentId())) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
    }

    private ChatSession getOrCreateSession(Long userId, Long sessionId, String firstContent) {
        if (sessionId == null) {
            ChatSession session = new ChatSession();
            session.setUserId(userId);
            session.setTitle(truncate(firstContent, 20));
            session.setCreateTime(LocalDateTime.now());
            session.setUpdateTime(LocalDateTime.now());
            chatSessionMapper.insert(session);
            return session;
        }
        ChatSession session = chatSessionMapper.getById(sessionId);
        if (session == null) {
            throw new BaseException(MessageConstant.SESSION_NOT_FOUND);
        }
        if (!session.getUserId().equals(userId)) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        return session;
    }

    private AiChatData callChat(Long userId, Long sessionId, String question, ModelSetting target) {
        List<ChatMessage> history = chatMessageMapper.listRecent(sessionId, MAX_HISTORY);
        Collections.reverse(history);

        List<AiMessage> messages = new ArrayList<>();
        for (ChatMessage message : history) {
            messages.add(new AiMessage(message.getRole(), message.getContent()));
        }

        AiChatRequest request = new AiChatRequest();
        request.setUserId(userId);
        request.setSessionId(sessionId);
        request.setMessages(messages);
        request.setModel(target.getModel());
        request.setBaseUrl(target.getBaseUrl());
        request.setApiKey(target.getApiKey());

        try {
            AiResult<AiChatData> resp = aiClient.chat(request);
            if (!resp.isSuccess() || resp.getData() == null) {
                throw new AiServiceException(resp.getMsg() == null ? MessageConstant.GENERATE_FAILED : resp.getMsg());
            }
            return resp.getData();
        } catch (FeignException e) {
            log.error("调用 AI 服务失败：", e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
        }
    }

    private void saveKnowledgePoints(Long userId, List<String> points) {
        if (points == null) {
            return;
        }
        for (String point : points) {
            if (!StringUtils.hasText(point)) {
                continue;
            }
            KnowledgePoint kp = new KnowledgePoint();
            kp.setUserId(userId);
            kp.setName(truncate(point, 50));
            kp.setCreateTime(LocalDateTime.now());
            knowledgePointMapper.insert(kp);
        }
    }

    @Override
    public ModelOptionsVO listModels() {
        AiResult<AiModelsData> resp;
        try {
            resp = aiClient.models();
        } catch (FeignException e) {
            log.error("获取可选模型清单失败：", e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
        }
        if (!resp.isSuccess() || resp.getData() == null) {
            throw new AiServiceException(resp.getMsg() == null ? MessageConstant.AI_SERVICE_BUSY : resp.getMsg());
        }
        AiModelsData data = resp.getData();

        List<ModelOptionVO> options = new ArrayList<>();
        if (data.getModels() != null) {
            for (AiModelInfo item : data.getModels()) {
                ModelOptionVO option = new ModelOptionVO();
                option.setId(item.getId());
                option.setLabel(item.getLabel());
                options.add(option);
            }
        }
        ModelOptionsVO vo = new ModelOptionsVO();
        vo.setDefaultModel(data.getDefaultModel());
        // 用户在「设置」页配过模型的话，用他的作为默认值
        ModelSetting target = modelSettingService.resolve(BaseContext.getCurrentId(), null);
        if (StringUtils.hasText(target.getModel())) {
            vo.setDefaultModel(target.getModel());
        }
        vo.setModels(options);
        return vo;
    }

    private String truncate(String text, int max) {
        if (text == null) {
            return "";
        }
        return text.length() > max ? text.substring(0, max) : text;
    }
}
