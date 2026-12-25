package com.just.studymate.service;

import com.github.pagehelper.PageHelper;
import com.github.pagehelper.PageInfo;
import com.just.studymate.client.AiClient;
import com.just.studymate.client.dto.AiChatData;
import com.just.studymate.client.dto.AiChatRequest;
import com.just.studymate.client.dto.AiMessage;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.AiServiceException;
import com.just.studymate.exception.BaseException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.CommunityMapper;
import com.just.studymate.mapper.ContentReportMapper;
import com.just.studymate.mapper.DocMapper;
import com.just.studymate.mapper.UserMapper;
import com.just.studymate.pojo.dto.CommunityCommentDTO;
import com.just.studymate.pojo.dto.CommunityPostDTO;
import com.just.studymate.pojo.dto.CommunityVisibilityDTO;
import com.just.studymate.pojo.dto.ContentReportDTO;
import com.just.studymate.pojo.dto.ContentReportHandleDTO;
import com.just.studymate.pojo.entity.CommunityComment;
import com.just.studymate.pojo.entity.CommunityPost;
import com.just.studymate.pojo.entity.Doc;
import com.just.studymate.pojo.entity.ContentReport;
import com.just.studymate.pojo.entity.ModelSetting;
import com.just.studymate.pojo.entity.User;
import com.just.studymate.pojo.vo.CommunityCommentVO;
import com.just.studymate.pojo.vo.CommunityPostVO;
import com.just.studymate.pojo.vo.ContentReportVO;
import com.just.studymate.result.PageResult;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.io.File;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Service
@Slf4j
public class CommunityService {

    private static final Set<String> POST_TYPES = Set.of("question", "resource");

    @Autowired
    private CommunityMapper communityMapper;
    @Autowired
    private ContentReportMapper contentReportMapper;
    @Autowired
    private DocMapper docMapper;
    @Autowired
    private UserMapper userMapper;
    @Autowired
    private ModelSettingService modelSettingService;
    @Autowired
    private AiClient aiClient;

    public PageResult<CommunityPostVO> listPosts(Integer page, Integer pageSize, String postType) {
        page = page == null || page < 1 ? 1 : page;
        pageSize = pageSize == null || pageSize < 1 ? 10 : Math.min(pageSize, 50);
        String type = StringUtils.hasText(postType) ? postType.trim().toLowerCase() : "all";
        if (!"all".equals(type) && !POST_TYPES.contains(type)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        Long userId = BaseContext.getCurrentId();
        PageHelper.startPage(page, pageSize);
        List<CommunityPostVO> list = communityMapper.selectPosts("all".equals(type) ? null : type, userId, isAdmin(userId));
        PageInfo<CommunityPostVO> pageInfo = new PageInfo<>(list);
        return new PageResult<>(pageInfo.getTotal(), list);
    }

    public CommunityPostVO getPost(Long postId) {
        Long userId = BaseContext.getCurrentId();
        CommunityPostVO vo = communityMapper.selectPostById(postId, userId);
        if (vo == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        if (!canViewPost(vo.getVisibility(), vo.getUserId(), userId)) {
            throw new BaseException("帖子不存在或仅发布者本人可见");
        }
        vo.setComments(communityMapper.selectComments(postId, userId));
        return vo;
    }

    public CommunityPostVO createPost(CommunityPostDTO dto) {
        Long userId = BaseContext.getCurrentId();
        if (dto == null) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        String type = StringUtils.hasText(dto.getPostType()) ? dto.getPostType().trim().toLowerCase() : "question";
        if (!POST_TYPES.contains(type)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        String title = dto.getTitle() == null ? "" : dto.getTitle().trim();
        if (title.length() < 2 || title.length() > 100) {
            throw new ParameterErrorException("帖子标题需为 2~100 字");
        }
        String content = dto.getContent() == null ? "" : dto.getContent().trim();
        if (content.length() > 2000) {
            throw new ParameterErrorException("帖子内容最多 2000 字");
        }
        Doc doc = null;
        if ("resource".equals(type)) {
            if (dto.getDocId() == null) {
                throw new ParameterErrorException("请选择要分享的个人资料");
            }
            doc = docMapper.getById(dto.getDocId());
            if (doc == null) {
                throw new BaseException(MessageConstant.DOC_NOT_FOUND);
            }
            boolean shared = doc.getIsShared() != null && doc.getIsShared() == 1;
            if (!userId.equals(doc.getUserId()) || shared) {
                throw new BaseException("只能分享自己的个人资料");
            }
            if (!"READY".equals(doc.getStatus())) {
                throw new BaseException("只有解析完成的个人资料才能分享");
            }
            if (communityMapper.countResourcePostByDoc(userId, doc.getId()) > 0) {
                throw new BaseException("该资料已经分享到社区了");
            }
        }
        LocalDateTime now = LocalDateTime.now();
        CommunityPost post = new CommunityPost();
        post.setUserId(userId);
        post.setPostType(type);
        post.setTitle(title);
        post.setContent(content.isEmpty() ? null : content);
        post.setDocId(doc == null ? null : doc.getId());
        post.setLikeCount(0);
        post.setCommentCount(0);
        post.setShareCount(0);
        post.setDownloadCount(0);
        post.setVisibility("PUBLIC");
        post.setCreateTime(now);
        post.setUpdateTime(now);
        communityMapper.insertPost(post);
        return getPost(post.getId());
    }

    @Transactional
    public void deletePost(Long postId) {
        Long userId = BaseContext.getCurrentId();
        CommunityPost post = communityMapper.getPostEntity(postId);
        if (post == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        requireVisiblePost(post, userId);
        if (!userId.equals(post.getUserId()) && !isAdmin(userId)) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        deletePostCascade(postId);
    }

    @Transactional
    public void removeResourcePostsByDoc(Long docId) {
        List<Long> postIds = communityMapper.selectPostIdsByDoc(docId);
        if (postIds == null) {
            return;
        }
        for (Long postId : postIds) {
            deletePostCascade(postId);
        }
    }

    private void deletePostCascade(Long postId) {
        communityMapper.deleteCommentLikesByPost(postId);
        communityMapper.deleteCommentsByPost(postId);
        communityMapper.deletePostLikesByPost(postId);
        communityMapper.deletePostById(postId);
    }

    private boolean canViewPost(String visibility, Long authorId, Long userId) {
        return !"PRIVATE".equals(visibility) || isAdmin(userId) || (authorId != null && authorId.equals(userId));
    }

    private CommunityPost requireVisiblePost(CommunityPost post, Long userId) {
        if (post == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        if (!canViewPost(post.getVisibility(), post.getUserId(), userId)) {
            throw new BaseException("帖子不存在或仅发布者本人可见");
        }
        return post;
    }

    /** 管理员或发布者设置帖子可见性：PUBLIC 所有用户可见 / PRIVATE 仅发布者本人可见（管理员仍可管理）。 */
    public void setPostVisibility(Long postId, CommunityVisibilityDTO dto) {
        Long userId = BaseContext.getCurrentId();
        CommunityPost post = communityMapper.getPostEntity(postId);
        if (post == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        if (!userId.equals(post.getUserId()) && !isAdmin(userId)) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        String visibility = dto == null || dto.getVisibility() == null ? "" : dto.getVisibility().trim().toUpperCase();
        if (!"PUBLIC".equals(visibility) && !"PRIVATE".equals(visibility)) {
            throw new ParameterErrorException("可见范围只能是所有用户可见或仅发布者本人可见");
        }
        communityMapper.updatePostVisibility(postId, visibility);
    }

    @Transactional
    public Map<String, Object> togglePostLike(Long postId) {
        Long userId = BaseContext.getCurrentId();
        CommunityPost post = communityMapper.getPostEntity(postId);
        requireVisiblePost(post, userId);
        boolean liked;
        if (communityMapper.existsPostLike(postId, userId) > 0) {
            communityMapper.deletePostLike(postId, userId);
            communityMapper.decrementPostLike(postId);
            liked = false;
        } else {
            communityMapper.insertPostLike(postId, userId);
            communityMapper.incrementPostLike(postId);
            liked = true;
        }
        CommunityPost latest = communityMapper.getPostEntity(postId);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("liked", liked);
        result.put("likeCount", latest == null || latest.getLikeCount() == null ? 0 : latest.getLikeCount());
        return result;
    }

    @Transactional
    public void addComment(Long postId, CommunityCommentDTO dto) {
        Long userId = BaseContext.getCurrentId();
        CommunityPost post = communityMapper.getPostEntity(postId);
        requireVisiblePost(post, userId);
        String content = dto == null || dto.getContent() == null ? "" : dto.getContent().trim();
        if (content.isEmpty() || content.length() > 1000) {
            throw new ParameterErrorException("评论内容需为 1~1000 字");
        }
        CommunityComment comment = new CommunityComment();
        comment.setPostId(postId);
        comment.setUserId(userId);
        comment.setCommentType("user");
        comment.setContent(content);
        comment.setLikeCount(0);
        comment.setCreateTime(LocalDateTime.now());
        communityMapper.insertComment(comment);
        communityMapper.incrementPostComment(postId);
    }

    @Transactional
    public void deleteComment(Long commentId) {
        Long userId = BaseContext.getCurrentId();
        CommunityComment comment = communityMapper.getCommentEntity(commentId);
        if (comment == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        CommunityPost post = communityMapper.getPostEntity(comment.getPostId());
        // 普通删除只允许贴主与评论发布者；管理员不能直接删评论，只能通过举报审核处理。
        boolean canDelete = (comment.getUserId() != null && userId.equals(comment.getUserId()))
                || (post != null && userId.equals(post.getUserId()));
        if (!canDelete) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        deleteCommentCascade(comment);
    }

    private void deleteCommentCascade(CommunityComment comment) {
        communityMapper.deleteCommentLikesByComment(comment.getId());
        communityMapper.deleteCommentById(comment.getId());
        communityMapper.decrementPostComment(comment.getPostId());
    }

    /** 用户举报其他用户/助教的帖子或评论，等待管理员审核。 */
    public void reportContent(ContentReportDTO dto) {
        Long reporterId = BaseContext.getCurrentId();
        if (dto == null || dto.getTargetId() == null) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        String type = StringUtils.hasText(dto.getTargetType()) ? dto.getTargetType().trim().toUpperCase() : "";
        if (!"POST".equals(type) && !"COMMENT".equals(type)) {
            throw new ParameterErrorException("举报对象类型只能是帖子或评论");
        }
        String reason = dto.getReason() == null ? "" : dto.getReason().trim();
        if (reason.isEmpty() || reason.length() > 50) {
            throw new ParameterErrorException("请选择或填写 1~50 字的举报理由");
        }
        String detail = dto.getDetail() == null ? null : dto.getDetail().trim();
        if (detail != null && detail.length() > 500) {
            throw new ParameterErrorException("补充说明最多 500 字");
        }
        ContentReport report = new ContentReport();
        report.setReporterId(reporterId);
        report.setTargetType(type);
        report.setTargetId(dto.getTargetId());
        if ("POST".equals(type)) {
            CommunityPost post = communityMapper.getPostEntity(dto.getTargetId());
            if (post == null) {
                throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
            }
            requireVisiblePost(post, reporterId);
            if (reporterId.equals(post.getUserId())) {
                throw new BaseException("不能举报自己的帖子");
            }
            report.setTargetPostId(post.getId());
            report.setTargetUserId(post.getUserId());
            report.setTargetTitle(truncate(post.getTitle(), 200));
            report.setTargetExcerpt(truncate(StringUtils.hasText(post.getContent()) ? post.getContent() : post.getTitle(), 5000));
        } else {
            CommunityComment comment = communityMapper.getCommentEntity(dto.getTargetId());
            if (comment == null) {
                throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
            }
            requireVisiblePost(communityMapper.getPostEntity(comment.getPostId()), reporterId);
            if (comment.getUserId() != null && reporterId.equals(comment.getUserId())) {
                throw new BaseException("不能举报自己的评论");
            }
            report.setTargetPostId(comment.getPostId());
            report.setTargetUserId(comment.getUserId());
            report.setTargetExcerpt(truncate(comment.getContent(), 5000));
        }
        if (contentReportMapper.countPendingByReporter(reporterId, type, dto.getTargetId()) > 0) {
            throw new BaseException("你已举报该内容，请等待管理员处理");
        }
        report.setReason(reason);
        report.setDetail(detail == null || detail.isEmpty() ? null : detail);
        report.setStatus("PENDING");
        report.setCreateTime(LocalDateTime.now());
        contentReportMapper.insert(report);
    }

    public List<ContentReportVO> listReports(String statusParam) {
        requireAdmin(BaseContext.getCurrentId());
        String status = StringUtils.hasText(statusParam) ? statusParam.trim().toUpperCase() : null;
        if (status != null && !Set.of("PENDING", "REMOVED", "IGNORED").contains(status)) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        return contentReportMapper.listReports(status);
    }

    @Transactional
    public void handleReport(Long reportId, ContentReportHandleDTO dto) {
        Long adminId = BaseContext.getCurrentId();
        requireAdmin(adminId);
        ContentReport report = contentReportMapper.getById(reportId);
        if (report == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        if (!"PENDING".equals(report.getStatus())) {
            throw new BaseException("该举报已处理，请刷新列表");
        }
        String action = dto == null || dto.getAction() == null ? "" : dto.getAction().trim().toUpperCase();
        if (!"DELETE".equals(action) && !"IGNORE".equals(action)) {
            throw new ParameterErrorException("处理动作只能是删除内容或忽略举报");
        }
        String note = dto.getAdminNote() == null ? null : dto.getAdminNote().trim();
        if (note != null && note.length() > 500) {
            throw new ParameterErrorException("处理备注最多 500 字");
        }
        String nextStatus;
        if ("DELETE".equals(action)) {
            if ("POST".equals(report.getTargetType())) {
                deletePostCascade(report.getTargetId());
            } else if ("COMMENT".equals(report.getTargetType())) {
                CommunityComment comment = communityMapper.getCommentEntity(report.getTargetId());
                if (comment != null) deleteCommentCascade(comment);
            }
            nextStatus = "REMOVED";
        } else {
            nextStatus = "IGNORED";
        }
        contentReportMapper.markHandled(reportId, nextStatus, note == null || note.isEmpty() ? null : note,
                adminId, LocalDateTime.now());
    }

    private void requireAdmin(Long userId) {
        if (!isAdmin(userId)) {
            throw new BaseException(MessageConstant.NO_PERMISSION);
        }
    }

    private String truncate(String value, int max) {
        if (value == null) return null;
        return value.length() <= max ? value : value.substring(0, max);
    }

    @Transactional
    public Map<String, Object> toggleCommentLike(Long commentId) {
        Long userId = BaseContext.getCurrentId();
        CommunityComment comment = communityMapper.getCommentEntity(commentId);
        if (comment == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        if ("ai".equals(comment.getCommentType())) {
            throw new BaseException("AI 回答不支持点赞");
        }
        requireVisiblePost(communityMapper.getPostEntity(comment.getPostId()), userId);
        boolean liked;
        if (communityMapper.existsCommentLike(commentId, userId) > 0) {
            communityMapper.deleteCommentLike(commentId, userId);
            communityMapper.decrementCommentLike(commentId);
            liked = false;
        } else {
            communityMapper.insertCommentLike(commentId, userId);
            communityMapper.incrementCommentLike(commentId);
            liked = true;
        }
        CommunityComment latest = communityMapper.getCommentEntity(commentId);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("liked", liked);
        result.put("likeCount", latest == null || latest.getLikeCount() == null ? 0 : latest.getLikeCount());
        return result;
    }

    public Map<String, Object> sharePost(Long postId) {
        Long userId = BaseContext.getCurrentId();
        CommunityPost post = communityMapper.getPostEntity(postId);
        requireVisiblePost(post, userId);
        communityMapper.incrementPostShare(postId);
        CommunityPost latest = communityMapper.getPostEntity(postId);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("shareCount", latest == null || latest.getShareCount() == null ? 0 : latest.getShareCount());
        return result;
    }

    @Transactional
    public void aiAnswer(Long postId) {
        Long userId = BaseContext.getCurrentId();
        CommunityPost post = communityMapper.getPostEntity(postId);
        if (post == null) {
            throw new BaseException(MessageConstant.RECORD_NOT_FOUND);
        }
        if (!"question".equals(post.getPostType())) {
            throw new BaseException("只有提问帖可以请 AI 回答");
        }
        if (!userId.equals(post.getUserId())) {
            throw new BaseException("只有提问者本人可以请 AI 回答");
        }
        if (communityMapper.countAiComment(postId) > 0) {
            throw new BaseException("该问题已经有 AI 回答了");
        }

        String question = post.getTitle() == null ? "" : post.getTitle().trim();
        if (StringUtils.hasText(post.getContent())) {
            question += "\n补充说明：" + post.getContent().trim();
        }
        if (question.length() > 1600) {
            question = question.substring(0, 1600);
        }
        String prompt = "你正在学习社区中回答一位同学的问题。请直接、准确、简洁地回答，必要时给出例子；"
                + "若不确定或需要更多资料，请明确说明需要核实。\n\n问题：" + question;

        ModelSetting target = modelSettingService.resolve(userId, null);
        AiChatRequest request = new AiChatRequest();
        request.setUserId(userId);
        List<AiMessage> messages = new ArrayList<>();
        messages.add(new AiMessage("user", prompt));
        request.setMessages(messages);
        request.setModel(target.getModel());
        request.setBaseUrl(target.getBaseUrl());
        request.setApiKey(target.getApiKey());
        AiChatData data;
        try {
            AiResult<AiChatData> resp = aiClient.chat(request);
            if (!resp.isSuccess() || resp.getData() == null) {
                throw new AiServiceException(resp.getMsg() == null ? MessageConstant.GENERATE_FAILED : resp.getMsg());
            }
            data = resp.getData();
        } catch (FeignException e) {
            log.error("社区 AI 回答调用失败：postId={}", postId, e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
        }
        if (!StringUtils.hasText(data.getAnswer())) {
            throw new AiServiceException(MessageConstant.GENERATE_FAILED);
        }
        CommunityComment comment = new CommunityComment();
        comment.setPostId(postId);
        comment.setUserId(null);
        comment.setCommentType("ai");
        comment.setContent(data.getAnswer().trim());
        comment.setAiModel(StringUtils.hasText(data.getModel()) ? data.getModel() : target.getModel());
        comment.setLikeCount(0);
        comment.setCreateTime(LocalDateTime.now());
        communityMapper.insertComment(comment);
        communityMapper.incrementPostComment(postId);
    }

    public Doc getDownloadDoc(Long postId) {
        Long userId = BaseContext.getCurrentId();
        CommunityPost post = communityMapper.getPostEntity(postId);
        requireVisiblePost(post, userId);
        if (!"resource".equals(post.getPostType()) || post.getDocId() == null) {
            throw new BaseException("该帖子不是资料分享帖");
        }
        Doc doc = docMapper.getById(post.getDocId());
        if (doc == null || !"READY".equals(doc.getStatus())) {
            throw new BaseException("该分享资料当前不可下载");
        }
        String storagePath = doc.getStoragePath();
        File file = storagePath == null || storagePath.isBlank() ? null : new File(storagePath);
        if (file == null || !file.exists() || !file.isFile()) {
            throw new BaseException("分享资料文件不存在或已被删除");
        }
        communityMapper.incrementPostDownload(postId);
        return doc;
    }

    private boolean isAdmin(Long userId) {
        User user = userMapper.getById(userId);
        return user != null && "ADMIN".equals(user.getRole());
    }
}
