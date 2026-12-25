package com.just.studymate.service.impl;

import com.github.pagehelper.PageHelper;
import com.github.pagehelper.PageInfo;
import com.just.studymate.client.AiClient;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.client.dto.AiMessage;
import com.just.studymate.client.dto.DocDeleteRequest;
import com.just.studymate.client.dto.DocParseData;
import com.just.studymate.client.dto.DocQaData;
import com.just.studymate.client.dto.DocQaRequest;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.AiServiceException;
import com.just.studymate.exception.BaseException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.ChatMessageMapper;
import com.just.studymate.mapper.ChatSessionMapper;
import com.just.studymate.mapper.DocMapper;
import com.just.studymate.mapper.FavoriteMapper;
import com.just.studymate.mapper.KnowledgePointMapper;
import com.just.studymate.mapper.StudyRecordMapper;
import com.just.studymate.mapper.UserMapper;
import com.just.studymate.pojo.dto.DocQaDTO;
import com.just.studymate.pojo.dto.DocMetadataDTO;
import com.just.studymate.pojo.entity.ChatMessage;
import com.just.studymate.pojo.entity.ChatSession;
import com.just.studymate.pojo.entity.Doc;
import com.just.studymate.pojo.entity.KnowledgePoint;
import com.just.studymate.pojo.entity.ModelSetting;
import com.just.studymate.pojo.entity.StudyRecord;
import com.just.studymate.pojo.entity.User;
import com.just.studymate.pojo.vo.ChatSendVO;
import com.just.studymate.pojo.vo.DocVO;
import com.just.studymate.result.PageResult;
import com.just.studymate.service.DocService;
import com.just.studymate.service.CommunityService;
import com.just.studymate.service.ModelSettingService;
import com.just.studymate.utils.JsonUtil;
import com.just.studymate.utils.SimpleMultipartFile;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import java.io.File;
import java.nio.file.Files;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
@Slf4j
public class DocServiceImpl implements DocService {

    @Autowired
    private AiClient aiClient;
    @Autowired
    private DocMapper docMapper;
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
    private FavoriteMapper favoriteMapper;
    @Autowired
    private UserMapper userMapper;
    @Autowired
    private CommunityService communityService;
    @Autowired
    @Qualifier("parseExecutor")
    private ThreadPoolTaskExecutor parseExecutor;

    @Override
    public DocVO upload(MultipartFile file, String course, String chapter, String version, String scope) {
        Long userId = BaseContext.getCurrentId();
        String uploadScope = scope == null || scope.isBlank() ? "personal" : scope.trim().toLowerCase();
        if (!"personal".equals(uploadScope) && !"shared".equals(uploadScope)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if ("shared".equals(uploadScope) && !isAdmin(userId)) {
            throw new BaseException("只有管理员可以管理共享资料库");
        }
        if (file == null || file.isEmpty() || !StringUtils.hasText(file.getOriginalFilename())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        String originalName = file.getOriginalFilename();
        String lowerName = originalName.toLowerCase();
        if (!lowerName.endsWith(".pdf") && !lowerName.endsWith(".doc") && !lowerName.endsWith(".docx")) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (file.getSize() > 20L * 1024 * 1024) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        String fileType = lowerName.endsWith(".pdf") ? "pdf" : (lowerName.endsWith(".doc") ? "doc" : "docx");
        Doc doc = new Doc();
        doc.setUserId(userId);
        doc.setIsShared("shared".equals(uploadScope) ? 1 : 0);
        doc.setFileName(originalName);
        doc.setCourse(cleanMeta(course, 100));
        doc.setChapter(cleanMeta(chapter, 100));
        doc.setVersion(cleanMeta(version, 50) == null ? "1.0" : cleanMeta(version, 50));
        doc.setFileSize(file.getSize());
        doc.setFileType(fileType);
        doc.setStoragePath("./uploads/" + System.currentTimeMillis() + "_" + originalName);
        doc.setStatus("PARSING");
        doc.setCreateTime(LocalDateTime.now());
        doc.setUpdateTime(LocalDateTime.now());
        docMapper.insert(doc);

        // 注意：必须先读取字节再落盘。Tomcat 的 MultipartFile 在 transferTo 之后临时文件已被移动，
        // 再次 getBytes() 会失败（旧实现把异常吞成空数组，Python 收到空文件后直接判解析失败）。
        // 这里统一「读一次、写一份、用同一份字节去解析」。
        byte[] bytes = readBytes(file);
        if (bytes.length == 0) {
            docMapper.updateParseResult(doc.getId(), "FAILED", MessageConstant.DOC_PARSE_FAILED, null, null, null);
            throw new BaseException(MessageConstant.DOC_PARSE_FAILED);
        }

        try {
            File dest = new File(doc.getStoragePath());
            if (!dest.getParentFile().exists()) {
                dest.getParentFile().mkdirs();
            }
            Files.write(dest.toPath(), bytes);
        } catch (Exception e) {
            log.error("文件保存失败：", e);
            throw new BaseException(MessageConstant.DOC_PARSE_FAILED);
        }

        Long docId = doc.getId();
        String fileName = originalName;
        parseExecutor.execute(() -> parseAsync(docId, userId, fileName, bytes));

        return toDocVO(docMapper.getById(docId), userId, isAdmin(userId));
    }

    private byte[] readBytes(MultipartFile file) {
        try {
            return file.getBytes();
        } catch (Exception e) {
            return new byte[0];
        }
    }

    private void parseAsync(Long docId, Long userId, String fileName, byte[] bytes) {
        try {
            MultipartFile mf = new SimpleMultipartFile(fileName, bytes);
            Doc current = docMapper.getById(docId);
            AiResult<DocParseData> resp = aiClient.parseDoc(
                    mf, docId, userId,
                    current == null ? null : current.getCourse(),
                    current == null ? null : current.getChapter(),
                    current == null ? null : current.getVersion()
            );
            if (!resp.isSuccess() || resp.getData() == null) {
                String reason = resp.getMsg() == null ? MessageConstant.DOC_PARSE_FAILED : resp.getMsg();
                docMapper.updateParseResult(docId, "FAILED", reason, null, null, null);
                log.info("文档解析失败：docId={}，reason={}", docId, reason);
                return;
            }
            DocParseData data = resp.getData();
            docMapper.updateParseResult(docId, "READY", null, data.getSummary(),
                    JsonUtil.toJson(data.getKnowledgePoints()), data.getChunkCount());
            log.info("文档解析成功：docId={}，chunkCount={}", docId, data.getChunkCount());
        } catch (FeignException e) {
            log.error("调用文档解析服务失败：", e);
            docMapper.updateParseResult(docId, "FAILED", MessageConstant.DOC_PARSE_FAILED, null, null, null);
        } catch (Exception e) {
            log.error("文档解析异常：", e);
            docMapper.updateParseResult(docId, "FAILED", MessageConstant.DOC_PARSE_FAILED, null, null, null);
        }
    }

    @Override
    public PageResult<DocVO> listDocs(Integer page, Integer pageSize, String scope) {
        page = page == null || page < 1 ? 1 : page;
        pageSize = pageSize == null || pageSize < 1 ? 10 : (pageSize > 50 ? 50 : pageSize);
        String listScope = scope == null || scope.isBlank() ? "personal" : scope.trim().toLowerCase();
        if (!List.of("personal", "shared", "all").contains(listScope)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        Long userId = BaseContext.getCurrentId();
        boolean admin = isAdmin(userId);
        PageHelper.startPage(page, pageSize);
        List<Doc> docs = docMapper.selectPage(userId, listScope);
        PageInfo<Doc> pageInfo = new PageInfo<>(docs);
        List<DocVO> list = new ArrayList<>();
        for (Doc doc : docs) {
            DocVO vo = toDocVO(doc, userId, admin);
            vo.setFavorite(favoriteMapper.exists(userId, vo.getDocId()) > 0);
            list.add(vo);
        }
        return new PageResult<>(pageInfo.getTotal(), list);
    }

    @Override
    public DocVO getDoc(Long docId) {
        Long userId = BaseContext.getCurrentId();
        Doc doc = getAccessibleDoc(docId);
        DocVO vo = toDocVO(doc, userId, isAdmin(userId));
        vo.setFavorite(favoriteMapper.exists(userId, docId) > 0);
        return vo;
    }

    @Override
    public void deleteDoc(Long docId) {
        Doc doc = getManageableDoc(docId);
        docMapper.deleteById(docId);
        favoriteMapper.removeByDoc(docId);
        // 资料被删除后，社区中引用该资料的个人分享帖也一并下架，避免留下无法下载的死链。
        communityService.removeResourcePostsByDoc(docId);
        // 删除资料时同步清理落盘文件；失败只记录日志，不影响业务删除与向量清理
        if (StringUtils.hasText(doc.getStoragePath())) {
            try {
                Files.deleteIfExists(new File(doc.getStoragePath()).toPath());
            } catch (Exception e) {
                log.warn("删除本地资料文件失败：docId={}，path={}", docId, doc.getStoragePath(), e);
            }
        }
        Long userId = BaseContext.getCurrentId();
        parseExecutor.execute(() -> {
            try {
                aiClient.deleteDoc(new DocDeleteRequest(docId, userId));
            } catch (Exception e) {
                log.error("通知删除文档向量失败：docId={}", docId, e);
            }
        });
    }

    @Override
    public ChatSendVO qaDoc(DocQaDTO docQaDTO) {
        Long userId = BaseContext.getCurrentId();
        if (docQaDTO == null || docQaDTO.getDocIds() == null || docQaDTO.getDocIds().isEmpty()
                || docQaDTO.getDocIds().size() > 5
                || !StringUtils.hasText(docQaDTO.getQuestion()) || docQaDTO.getQuestion().length() > 2000) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        for (Long docId : docQaDTO.getDocIds()) {
            Doc doc = docMapper.getById(docId);
            if (doc == null) {
                throw new BaseException(MessageConstant.DOC_NOT_FOUND);
            }
            if (!isSharedDoc(doc) && !doc.getUserId().equals(userId)) {
                throw new BaseException(MessageConstant.NO_PERMISSION);
            }
            if (!"READY".equals(doc.getStatus())) {
                throw new BaseException(MessageConstant.DOC_NOT_READY);
            }
        }

        ChatSession session = getOrCreateSession(userId, docQaDTO.getSessionId(), docQaDTO.getQuestion());
        ModelSetting target = modelSettingService.resolve(userId, docQaDTO.getModel());

        // 取当前问题之前的最近对话，供 Python 做指代消解与查询改写
        List<ChatMessage> recent = chatMessageMapper.listRecent(session.getId(), 12);
        Collections.reverse(recent);
        List<AiMessage> history = new ArrayList<>();
        for (ChatMessage item : recent) {
            if (StringUtils.hasText(item.getContent()) && ("user".equals(item.getRole()) || "assistant".equals(item.getRole()))) {
                history.add(new AiMessage(item.getRole(), truncate(item.getContent(), 1500)));
            }
        }

        ChatMessage userMessage = new ChatMessage();
        userMessage.setSessionId(session.getId());
        userMessage.setRole("user");
        userMessage.setContent(docQaDTO.getQuestion());
        userMessage.setCreateTime(LocalDateTime.now());
        chatMessageMapper.insert(userMessage);

        DocQaRequest request = new DocQaRequest();
        request.setUserId(userId);
        request.setDocIds(docQaDTO.getDocIds());
        request.setQuestion(docQaDTO.getQuestion());
        request.setHistory(history);
        request.setModel(target.getModel());
        request.setBaseUrl(target.getBaseUrl());
        request.setApiKey(target.getApiKey());
        AiResult<DocQaData> resp;
        try {
            resp = aiClient.qaDocs(request);
        } catch (FeignException e) {
            log.error("调用资料问答服务失败：", e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
        }
        if (!resp.isSuccess() || resp.getData() == null) {
            throw new AiServiceException(resp.getMsg() == null ? MessageConstant.GENERATE_FAILED : resp.getMsg());
        }
        DocQaData data = resp.getData();

        ChatMessage answerMessage = new ChatMessage();
        answerMessage.setSessionId(session.getId());
        answerMessage.setRole("assistant");
        answerMessage.setContent(data.getAnswer());
        answerMessage.setSources(JsonUtil.toJson(data.getSources()));
        answerMessage.setKnowledgePoints(JsonUtil.toJson(data.getKnowledgePoints()));
        answerMessage.setModel(data.getModel() != null ? data.getModel() : target.getModel());
        answerMessage.setConfidence(data.getConfidence());
        answerMessage.setRefused(Boolean.TRUE.equals(data.getRefused()) ? 1 : 0);
        answerMessage.setQueryAnalysis(data.getQueryAnalysis() == null ? null : JsonUtil.toJson(data.getQueryAnalysis()));
        answerMessage.setCreateTime(LocalDateTime.now());
        chatMessageMapper.insert(answerMessage);
        chatSessionMapper.touch(session.getId());

        if (data.getKnowledgePoints() != null) {
            for (String point : data.getKnowledgePoints()) {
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

        StudyRecord record = new StudyRecord();
        record.setUserId(userId);
        record.setRecordType("doc_qa");
        record.setRefId(session.getId());
        record.setTitle(truncate(docQaDTO.getQuestion(), 20));
        record.setBrief(truncate(data.getAnswer(), 50));
        record.setCreateTime(LocalDateTime.now());
        studyRecordMapper.insert(record);

        ChatSendVO vo = new ChatSendVO();
        vo.setSessionId(session.getId());
        vo.setMessageId(answerMessage.getId());
        vo.setAnswer(data.getAnswer());
        vo.setSources(data.getSources());
        vo.setKnowledgePoints(data.getKnowledgePoints());
        vo.setModel(answerMessage.getModel());
        vo.setConfidence(data.getConfidence());
        vo.setConfidenceLabel(data.getConfidenceLabel());
        vo.setRefused(data.getRefused());
        vo.setCitationCoverage(data.getCitationCoverage());
        vo.setQueryAnalysis(data.getQueryAnalysis());
        vo.setCreateTime(answerMessage.getCreateTime());
        return vo;
    }

    @Override
    public DocVO updateMetadata(Long docId, DocMetadataDTO dto) {
        if (dto == null) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        Doc doc = getManageableDoc(docId);
        String course = dto.getCourse() == null ? doc.getCourse() : cleanMeta(dto.getCourse(), 100);
        String chapter = dto.getChapter() == null ? doc.getChapter() : cleanMeta(dto.getChapter(), 100);
        String version = dto.getVersion() == null ? doc.getVersion() : cleanMeta(dto.getVersion(), 50);
        if (version == null || version.isBlank()) {
            version = "1.0";
        }
        docMapper.updateMetadata(docId, course, chapter, version);
        Map<String, Object> meta = new LinkedHashMap<>();
        meta.put("docId", docId);
        meta.put("course", course == null ? "" : course);
        meta.put("chapter", chapter == null ? "" : chapter);
        meta.put("version", version);
        try {
            aiClient.syncRagMeta(meta);
        } catch (Exception e) {
            log.warn("同步资料元数据到 AI 索引失败（不影响数据库）：docId={}", docId, e);
        }
        return getDoc(docId);
    }

    @Override
    public void retryParse(Long docId) {
        Long userId = BaseContext.getCurrentId();
        Doc doc = getManageableDoc(docId);
        if ("PARSING".equals(doc.getStatus())) {
            throw new BaseException("文档正在解析中，请稍后再试");
        }
        File file = new File(doc.getStoragePath());
        if (!file.exists()) {
            throw new BaseException(MessageConstant.DOC_PARSE_FAILED);
        }
        byte[] bytes;
        try {
            bytes = Files.readAllBytes(file.toPath());
        } catch (Exception e) {
            log.error("重试解析读取文件失败：docId={}", docId, e);
            throw new BaseException(MessageConstant.DOC_PARSE_FAILED);
        }
        if (bytes.length == 0) {
            throw new BaseException(MessageConstant.DOC_PARSE_FAILED);
        }
        docMapper.resetForRetry(docId);
        parseExecutor.execute(() -> parseAsync(docId, userId, doc.getFileName(), bytes));
    }

    @Override
    public Map<String, Object> reindex(Long docId) {
        Doc doc = getManageableDoc(docId);
        if (!"READY".equals(doc.getStatus())) {
            throw new BaseException(MessageConstant.DOC_NOT_READY);
        }
        Map<String, Object> request = new LinkedHashMap<>();
        request.put("docId", docId);
        request.put("strategy", "stored");
        request.put("chunkSize", 700);
        request.put("chunkOverlap", 120);
        try {
            AiResult<Map<String, Object>> resp = aiClient.reindex(request);
            if (!resp.isSuccess() || resp.getData() == null) {
                throw new AiServiceException(resp.getMsg() == null ? MessageConstant.AI_SERVICE_BUSY : resp.getMsg());
            }
            return resp.getData();
        } catch (FeignException e) {
            log.error("调用索引重建失败：docId={}", docId, e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
        }
    }

    @Override
    public Map<String, Object> previewChunks(Long docId, Map<String, Object> options) {
        getAccessibleDoc(docId);
        Map<String, Object> request = new LinkedHashMap<>();
        if (options != null) {
            request.putAll(options);
        }
        request.put("docId", docId);
        if (!request.containsKey("strategy")) request.put("strategy", "stored");
        if (!request.containsKey("chunkSize")) request.put("chunkSize", 700);
        if (!request.containsKey("chunkOverlap")) request.put("chunkOverlap", 120);
        try {
            AiResult<Map<String, Object>> resp = aiClient.previewChunks(request);
            if (!resp.isSuccess() || resp.getData() == null) {
                throw new AiServiceException(resp.getMsg() == null ? MessageConstant.AI_SERVICE_BUSY : resp.getMsg());
            }
            return resp.getData();
        } catch (FeignException e) {
            log.error("获取分块预览失败：docId={}", docId, e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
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

    private Doc getAccessibleDoc(Long docId) {
        Doc doc = docMapper.getById(docId);
        if (doc == null) {
            throw new BaseException(MessageConstant.DOC_NOT_FOUND);
        }
        if (!isSharedDoc(doc) && !doc.getUserId().equals(BaseContext.getCurrentId())) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        return doc;
    }

    private Doc getManageableDoc(Long docId) {
        Doc doc = docMapper.getById(docId);
        if (doc == null) {
            throw new BaseException(MessageConstant.DOC_NOT_FOUND);
        }
        Long userId = BaseContext.getCurrentId();
        if (isSharedDoc(doc)) {
            if (!isAdmin(userId)) {
                throw new BaseException("只有管理员可以管理共享资料库");
            }
            return doc;
        }
        if (!doc.getUserId().equals(userId)) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        return doc;
    }

    private boolean isSharedDoc(Doc doc) {
        return doc != null && doc.getIsShared() != null && doc.getIsShared() == 1;
    }

    private boolean isAdmin(Long userId) {
        User user = userMapper.getById(userId);
        return user != null && "ADMIN".equals(user.getRole());
    }

    private DocVO toDocVO(Doc doc, Long userId, boolean admin) {
        DocVO vo = new DocVO();
        vo.setDocId(doc.getId());
        vo.setFileName(doc.getFileName());
        vo.setCourse(doc.getCourse());
        vo.setChapter(doc.getChapter());
        vo.setVersion(doc.getVersion() == null ? "1.0" : doc.getVersion());
        vo.setFileSize(doc.getFileSize());
        vo.setFileType(doc.getFileType());
        vo.setStatus(doc.getStatus());
        vo.setFailReason(doc.getFailReason());
        vo.setSummary(doc.getSummary());
        vo.setKnowledgePoints(JsonUtil.parseStringList(doc.getKnowledgePoints()));
        vo.setChunkCount(doc.getChunkCount());
        vo.setCreateTime(doc.getCreateTime());
        vo.setUpdateTime(doc.getUpdateTime());
        boolean shared = isSharedDoc(doc);
        vo.setShared(shared);
        vo.setEditable(admin || (!shared && doc.getUserId() != null && doc.getUserId().equals(userId)));
        return vo;
    }

    private String cleanMeta(String value, int maxLength) {
        if (value == null) {
            return null;
        }
        String text = value.trim();
        if (text.length() > maxLength) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        return text.isEmpty() ? null : text;
    }

    private String truncate(String text, int max) {
        if (text == null) {
            return "";
        }
        return text.length() > max ? text.substring(0, max) : text;
    }
}
