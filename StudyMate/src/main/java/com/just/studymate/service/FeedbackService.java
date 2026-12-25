package com.just.studymate.service;

import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.BaseException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.AnswerFeedbackMapper;
import com.just.studymate.mapper.ChatMessageMapper;
import com.just.studymate.mapper.ChatSessionMapper;
import com.just.studymate.pojo.dto.FeedbackDTO;
import com.just.studymate.pojo.entity.AnswerFeedback;
import com.just.studymate.pojo.entity.ChatMessage;
import com.just.studymate.pojo.entity.ChatSession;
import com.just.studymate.pojo.vo.FeedbackVO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.time.LocalDateTime;

@Service
public class FeedbackService {

    @Autowired
    private AnswerFeedbackMapper feedbackMapper;
    @Autowired
    private ChatMessageMapper chatMessageMapper;
    @Autowired
    private ChatSessionMapper chatSessionMapper;

    public FeedbackVO submit(FeedbackDTO dto) {
        Long userId = BaseContext.getCurrentId();
        if (dto == null || dto.getMessageId() == null
                || (!"useful".equals(dto.getRating()) && !"useless".equals(dto.getRating()))) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        String reason = dto.getReason() == null ? null : dto.getReason().trim();
        String correction = dto.getCorrection() == null ? null : dto.getCorrection().trim();
        if ((reason != null && reason.length() > 255) || (correction != null && correction.length() > 1000)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        ChatMessage message = chatMessageMapper.getById(dto.getMessageId());
        if (message == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        ChatSession session = chatSessionMapper.getById(message.getSessionId());
        if (session == null || !session.getUserId().equals(userId)) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        if (!"assistant".equals(message.getRole())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        AnswerFeedback fb = new AnswerFeedback();
        fb.setMessageId(dto.getMessageId());
        fb.setUserId(userId);
        fb.setRating(dto.getRating());
        fb.setReason(StringUtils.hasText(reason) ? reason : null);
        fb.setCorrection(StringUtils.hasText(correction) ? correction : null);
        fb.setStatus("OPEN");
        fb.setCreateTime(LocalDateTime.now());
        fb.setUpdateTime(LocalDateTime.now());
        feedbackMapper.upsert(fb);
        return toVO(feedbackMapper.getByMessageAndUser(dto.getMessageId(), userId));
    }

    public FeedbackVO getByMessage(Long messageId, Long userId) {
        return toVO(feedbackMapper.getByMessageAndUser(messageId, userId));
    }

    private FeedbackVO toVO(AnswerFeedback fb) {
        if (fb == null) return null;
        FeedbackVO vo = new FeedbackVO();
        vo.setId(fb.getId());
        vo.setMessageId(fb.getMessageId());
        vo.setUserId(fb.getUserId());
        vo.setRating(fb.getRating());
        vo.setReason(fb.getReason());
        vo.setCorrection(fb.getCorrection());
        vo.setStatus(fb.getStatus());
        vo.setAdminNote(fb.getAdminNote());
        vo.setCreateTime(fb.getCreateTime());
        vo.setUpdateTime(fb.getUpdateTime());
        return vo;
    }
}
