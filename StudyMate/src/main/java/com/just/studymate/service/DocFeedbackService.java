package com.just.studymate.service;

import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.BaseException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.DocFeedbackMapper;
import com.just.studymate.mapper.DocMapper;
import com.just.studymate.pojo.dto.DocFeedbackDTO;
import com.just.studymate.pojo.dto.FeedbackStatusDTO;
import com.just.studymate.pojo.entity.Doc;
import com.just.studymate.pojo.entity.DocFeedback;
import com.just.studymate.pojo.vo.DocFeedbackVO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Set;

@Service
public class DocFeedbackService {

    private static final Set<String> CATEGORIES = Set.of("内容错误", "表述不清", "内容缺失", "资料过时", "其他");
    private static final Set<String> STATUSES = Set.of("OPEN", "IN_PROGRESS", "RESOLVED", "IGNORED");

    @Autowired
    private DocFeedbackMapper docFeedbackMapper;
    @Autowired
    private DocMapper docMapper;
    @Autowired
    private AdminService adminService;

    public void submit(DocFeedbackDTO dto) {
        Long userId = BaseContext.getCurrentId();
        if (dto == null || dto.getDocId() == null
                || !StringUtils.hasText(dto.getCategory()) || !CATEGORIES.contains(dto.getCategory().trim())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        String content = dto.getContent() == null ? "" : dto.getContent().trim();
        if (content.isEmpty() || content.length() > 1000) {
            throw new ParameterErrorException("纠错说明需为 1~1000 字");
        }
        if (dto.getPageNo() != null && (dto.getPageNo() < 0 || dto.getPageNo() > 10000)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        Doc doc = docMapper.getById(dto.getDocId());
        if (doc == null) {
            throw new BaseException(MessageConstant.DOC_NOT_FOUND);
        }
        if (doc.getIsShared() == null || doc.getIsShared() != 1) {
            throw new BaseException("仅默认共享资料库支持纠错反馈");
        }
        LocalDateTime now = LocalDateTime.now();
        DocFeedback feedback = new DocFeedback();
        feedback.setDocId(dto.getDocId());
        feedback.setUserId(userId);
        feedback.setCategory(dto.getCategory().trim());
        feedback.setContent(content);
        feedback.setPageNo(dto.getPageNo());
        feedback.setStatus("OPEN");
        feedback.setCreateTime(now);
        feedback.setUpdateTime(now);
        docFeedbackMapper.insert(feedback);
    }

    public List<DocFeedbackVO> listAll() {
        adminService.requireAdmin();
        return docFeedbackMapper.listAll();
    }

    public void updateStatus(Long id, FeedbackStatusDTO dto) {
        adminService.requireAdmin();
        if (dto == null || !StringUtils.hasText(dto.getStatus())
                || !STATUSES.contains(dto.getStatus().trim().toUpperCase())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (dto.getAdminNote() != null && dto.getAdminNote().length() > 1000) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        DocFeedback existing = docFeedbackMapper.getById(id);
        if (existing == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        docFeedbackMapper.updateStatus(id, dto.getStatus().trim().toUpperCase(), dto.getAdminNote());
    }
}
