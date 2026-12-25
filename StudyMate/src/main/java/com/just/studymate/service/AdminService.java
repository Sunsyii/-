package com.just.studymate.service;

import com.just.studymate.client.AiClient;
import com.just.studymate.client.dto.AiModelsData;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.BaseException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.AnswerFeedbackMapper;
import com.just.studymate.mapper.UserMapper;
import com.just.studymate.pojo.dto.AdminUserUpdateDTO;
import com.just.studymate.pojo.dto.FeedbackStatusDTO;
import com.just.studymate.pojo.entity.AnswerFeedback;
import com.just.studymate.pojo.entity.User;
import com.just.studymate.pojo.vo.AdminUserVO;
import com.just.studymate.pojo.vo.FeedbackVO;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Service
@Slf4j
public class AdminService {

    private static final Set<String> ROLES = Set.of("USER", "ADMIN");
    private static final Set<String> FEEDBACK_STATUS = Set.of("OPEN", "IN_PROGRESS", "RESOLVED", "IGNORED");

    @Autowired
    private UserMapper userMapper;
    @Autowired
    private AnswerFeedbackMapper feedbackMapper;
    @Autowired
    private AiClient aiClient;

    public void requireAdmin() {
        User user = userMapper.getById(BaseContext.getCurrentId());
        if (user == null || !"ADMIN".equals(user.getRole())) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
    }

    public List<AdminUserVO> listUsers() {
        requireAdmin();
        return userMapper.listAdminUsers();
    }

    public void updateRole(Long userId, String role) {
        requireAdmin();
        if (!StringUtils.hasText(role) || !ROLES.contains(role.trim().toUpperCase())) {
            throw new ParameterErrorException("角色只能是 USER 或 ADMIN");
        }
        String next = role.trim().toUpperCase();
        if (userId.equals(BaseContext.getCurrentId()) && !"ADMIN".equals(next)) {
            throw new ParameterErrorException("不能取消自己的管理员权限");
        }
        User target = userMapper.getById(userId);
        if (target == null) {
            throw new BaseException("用户不存在");
        }
        userMapper.updateRole(userId, next);
    }

    public void updateUser(Long userId, AdminUserUpdateDTO dto) {
        requireAdmin();
        if (dto == null || userId == null) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        User target = userMapper.getById(userId);
        if (target == null) {
            throw new BaseException("用户不存在");
        }
        String nickname = dto.getNickname() == null ? null : dto.getNickname().trim();
        String email = dto.getEmail() == null ? null : dto.getEmail().trim();
        String major = dto.getMajor() == null ? null : dto.getMajor().trim();
        String grade = dto.getGrade() == null ? null : dto.getGrade().trim();
        if (nickname != null && nickname.length() > 20) {
            throw new ParameterErrorException("昵称最多 20 字");
        }
        if (StringUtils.hasText(email) && !email.matches("^\\S+@\\S+\\.\\S+$")) {
            throw new ParameterErrorException("邮箱格式不正确");
        }
        if (major != null && major.length() > 50) {
            throw new ParameterErrorException("专业最多 50 字");
        }
        if (grade != null && grade.length() > 20) {
            throw new ParameterErrorException("年级最多 20 字");
        }
        if (Boolean.TRUE.equals(dto.getBanned())) {
            if (target.getId().equals(BaseContext.getCurrentId())) {
                throw new ParameterErrorException("不能封禁自己的账号");
            }
            if ("ADMIN".equals(target.getRole())) {
                throw new ParameterErrorException("不能封禁管理员账号");
            }
        }
        User update = new User();
        update.setId(userId);
        update.setNickname(nickname);
        update.setEmail(email);
        update.setMajor(major);
        update.setGrade(grade);
        update.setBanned(dto.getBanned() == null ? null : (dto.getBanned() ? 1 : 0));
        update.setUpdateTime(java.time.LocalDateTime.now());
        userMapper.update(update);
    }

    public List<FeedbackVO> listBadcases() {
        requireAdmin();
        return feedbackMapper.listAdmin(300);
    }

    public void updateFeedback(Long id, FeedbackStatusDTO dto) {
        requireAdmin();
        if (dto == null || !StringUtils.hasText(dto.getStatus())
                || !FEEDBACK_STATUS.contains(dto.getStatus().trim().toUpperCase())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (dto.getAdminNote() != null && dto.getAdminNote().length() > 1000) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        AnswerFeedback existing = feedbackMapper.getById(id);
        if (existing == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        feedbackMapper.updateStatus(id, dto.getStatus().trim().toUpperCase(), dto.getAdminNote());
    }

    public Map<String, Object> feedbackStats() {
        requireAdmin();
        List<FeedbackVO> rows = feedbackMapper.listAdmin(500);
        int useful = 0, useless = 0, open = 0, inProgress = 0, resolved = 0, ignored = 0;
        Map<String, Integer> reasons = new LinkedHashMap<>();
        for (FeedbackVO row : rows) {
            if ("useful".equals(row.getRating())) useful++;
            if ("useless".equals(row.getRating())) useless++;
            switch (row.getStatus() == null ? "" : row.getStatus()) {
                case "OPEN" -> open++;
                case "IN_PROGRESS" -> inProgress++;
                case "RESOLVED" -> resolved++;
                case "IGNORED" -> ignored++;
                default -> { }
            }
            if ("useless".equals(row.getRating()) && StringUtils.hasText(row.getReason())) {
                reasons.merge(row.getReason(), 1, Integer::sum);
            }
        }
        Map<String, Object> stats = new LinkedHashMap<>();
        stats.put("total", rows.size());
        stats.put("useful", useful);
        stats.put("useless", useless);
        stats.put("usefulRate", rows.isEmpty() ? 0.0 : Math.round(useful * 10000.0 / rows.size()) / 100.0);
        stats.put("open", open);
        stats.put("inProgress", inProgress);
        stats.put("resolved", resolved);
        stats.put("ignored", ignored);
        List<Map<String, Object>> reasonRows = new ArrayList<>();
        reasons.forEach((k, v) -> {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("reason", k);
            item.put("count", v);
            reasonRows.add(item);
        });
        stats.put("reasons", reasonRows);
        return stats;
    }

    public Map<String, Object> system() {
        requireAdmin();
        Map<String, Object> result = new LinkedHashMap<>();
        try {
            AiResult<Object> health = aiClient.health();
            result.put("aiHealth", health.isSuccess() ? health.getData() : Map.of("status", "DOWN"));
        } catch (Exception e) {
            log.warn("读取 AI 健康状态失败：{}", e.getMessage());
            result.put("aiHealth", Map.of("status", "DOWN"));
        }
        try {
            AiResult<AiModelsData> models = aiClient.models();
            result.put("aiModels", models.isSuccess() ? models.getData() : null);
        } catch (Exception e) {
            result.put("aiModels", null);
        }
        try {
            AiResult<List<Map<String, Object>>> logs = aiClient.ragLogs();
            result.put("ragLogs", logs.isSuccess() ? logs.getData() : List.of());
        } catch (Exception e) {
            log.warn("读取 RAG 请求日志失败：{}", e.getMessage());
            result.put("ragLogs", List.of());
        }
        List<AdminUserVO> users = userMapper.listAdminUsers();
        int docs = 0, questions = 0, records = 0;
        for (AdminUserVO u : users) {
            docs += u.getDocCount() == null ? 0 : u.getDocCount();
            questions += u.getQuestionCount() == null ? 0 : u.getQuestionCount();
            records += u.getRecordCount() == null ? 0 : u.getRecordCount();
        }
        Map<String, Object> usage = new LinkedHashMap<>();
        usage.put("users", users.size());
        usage.put("docs", docs);
        usage.put("questions", questions);
        usage.put("records", records);
        result.put("usage", usage);
        result.put("feedback", feedbackStats());
        return result;
    }
}
