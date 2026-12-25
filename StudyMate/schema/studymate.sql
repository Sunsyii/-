-- =============================================
-- 智学伴 StudyMate 数据库初始化脚本
-- 数据库：studymate（接口文档第 7 节：数据归属 Java）
-- 使用：mysql -uroot -p < studymate.sql
-- =============================================

CREATE DATABASE IF NOT EXISTS studymate DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE studymate;

-- 用户表（A1~A5）
CREATE TABLE IF NOT EXISTS `user` (
    id          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '用户ID',
    username    VARCHAR(20)  NOT NULL COMMENT '用户名（3~20位，字母/数字/下划线）',
    password    VARCHAR(64)  NOT NULL COMMENT '密码（BCrypt 存储）',
    nickname    VARCHAR(20)  DEFAULT NULL COMMENT '昵称',
    email       VARCHAR(50)  DEFAULT NULL COMMENT '邮箱',
    major       VARCHAR(50)  DEFAULT NULL COMMENT '专业',
    grade       VARCHAR(20)  DEFAULT NULL COMMENT '年级',
    avatar      VARCHAR(255) DEFAULT NULL COMMENT '头像URL',
    role        VARCHAR(16)  NOT NULL DEFAULT 'USER' COMMENT '角色：USER / ADMIN',
    banned      TINYINT      NOT NULL DEFAULT 0 COMMENT '是否封禁：0否 1是',
    create_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
    update_time DATETIME     DEFAULT NULL COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_username (username)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '用户表';

-- 问答会话表（B1~B5，B5 重命名）
CREATE TABLE IF NOT EXISTS `chat_session` (
    id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '会话ID',
    user_id     BIGINT      NOT NULL COMMENT '用户ID',
    title       VARCHAR(50) NOT NULL COMMENT '会话标题',
    create_time DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME    DEFAULT NULL COMMENT '最近活跃时间',
    PRIMARY KEY (id),
    KEY idx_user (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '问答会话表';

-- 问答消息表（B1、B3）
CREATE TABLE IF NOT EXISTS `chat_message` (
    id              BIGINT   NOT NULL AUTO_INCREMENT COMMENT '消息ID',
    session_id      BIGINT   NOT NULL COMMENT '所属会话ID',
    role            VARCHAR(10) NOT NULL COMMENT '角色：user / assistant',
    content         TEXT     NOT NULL COMMENT '消息内容',
    sources         TEXT     DEFAULT NULL COMMENT '资料问答来源（JSON数组）',
    knowledge_points TEXT    DEFAULT NULL COMMENT '涉及知识点（JSON数组）',
    model           VARCHAR(64) DEFAULT NULL COMMENT '生成该回答所用模型（仅 assistant 有值）',
    confidence      DOUBLE      DEFAULT NULL COMMENT 'RAG 置信度 0~1',
    refused         TINYINT     NOT NULL DEFAULT 0 COMMENT '是否资料不足拒答',
    query_analysis  LONGTEXT    DEFAULT NULL COMMENT '查询理解结果 JSON',
    create_time     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发送时间',
    PRIMARY KEY (id),
    KEY idx_session (session_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '问答消息表';

-- 知识点记录表（B1/C5 落库，E3 聚合）
CREATE TABLE IF NOT EXISTS `knowledge_point` (
    id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '记录ID',
    user_id     BIGINT      NOT NULL COMMENT '用户ID',
    name        VARCHAR(50) NOT NULL COMMENT '知识点名称',
    create_time DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '提取时间',
    PRIMARY KEY (id),
    KEY idx_user (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '知识点记录表';

-- 课程文档表（C1~C4）
CREATE TABLE IF NOT EXISTS `doc` (
    id               BIGINT       NOT NULL AUTO_INCREMENT COMMENT '文档ID',
    user_id          BIGINT       NOT NULL COMMENT '用户ID',
    is_shared        TINYINT      NOT NULL DEFAULT 0 COMMENT '0 个人资料 / 1 共享默认资料库',
    file_name        VARCHAR(255) NOT NULL COMMENT '原始文件名',
    course           VARCHAR(100) DEFAULT NULL COMMENT '课程',
    chapter          VARCHAR(100) DEFAULT NULL COMMENT '章节',
    version          VARCHAR(50)  DEFAULT '1.0' COMMENT '资料版本',
    file_size        BIGINT       NOT NULL COMMENT '文件大小（字节）',
    file_type        VARCHAR(10)  NOT NULL COMMENT '文件类型：pdf / doc / docx',
    storage_path     VARCHAR(255) DEFAULT NULL COMMENT '服务器存储路径',
    status           VARCHAR(10)  NOT NULL DEFAULT 'PARSING' COMMENT '状态：PARSING / READY / FAILED',
    fail_reason      VARCHAR(255) DEFAULT NULL COMMENT '失败原因（status=FAILED 时）',
    summary          VARCHAR(500) DEFAULT NULL COMMENT '文档摘要（Python 返回）',
    knowledge_points TEXT         DEFAULT NULL COMMENT '知识点（JSON数组）',
    chunk_count      INT          DEFAULT NULL COMMENT '切分块数（Python 返回）',
    create_time      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
    update_time      DATETIME     DEFAULT NULL COMMENT '更新时间',
    PRIMARY KEY (id),
    KEY idx_user (user_id),
    KEY idx_shared_status (is_shared, status)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '课程文档表';

-- 生成记录表（D1~D5）
CREATE TABLE IF NOT EXISTS `generate_record` (
    id              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '记录ID',
    user_id         BIGINT       NOT NULL COMMENT '用户ID',
    type            VARCHAR(10)  NOT NULL COMMENT '类型：exercise / summary / advice',
    knowledge_point VARCHAR(255) DEFAULT NULL COMMENT '知识点（advice 类为 weakPoints 顿号拼接）',
    item_count      INT          DEFAULT NULL COMMENT '条目数（exercise 为题目数）',
    content         LONGTEXT     DEFAULT NULL COMMENT '生成内容（JSON，结构随 type）',
    title           VARCHAR(255) DEFAULT NULL COMMENT '列表展示标题',
    create_time     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '生成时间',
    PRIMARY KEY (id),
    KEY idx_user_type (user_id, type)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'AI 生成记录表';

-- 练习题掌握反馈表（D6，同一题重复提交覆盖）
CREATE TABLE IF NOT EXISTS `exercise_feedback` (
    id          BIGINT   NOT NULL AUTO_INCREMENT COMMENT '反馈ID',
    record_id   BIGINT   NOT NULL COMMENT '生成记录ID',
    user_id     BIGINT   NOT NULL COMMENT '用户ID',
    no          INT      NOT NULL COMMENT '题号',
    is_mastered TINYINT  NOT NULL DEFAULT 0 COMMENT '是否掌握：0未掌握 1已掌握',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '反馈时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_record_no (record_id, no)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '练习题掌握反馈表';

-- 学习记录流水表（B1/C5/D1/D2/D3 写入，E1/E2/E5 统计）
CREATE TABLE IF NOT EXISTS `study_record` (
    id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '记录ID',
    user_id     BIGINT      NOT NULL COMMENT '用户ID',
    record_type VARCHAR(10) NOT NULL COMMENT '类型：question / doc_qa / exercise / summary / advice',
    ref_id      BIGINT      DEFAULT NULL COMMENT '关联ID（会话或生成记录）',
    title       VARCHAR(50) DEFAULT NULL COMMENT '标题',
    brief       VARCHAR(100) DEFAULT NULL COMMENT '内容摘要',
    create_time DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发生时间',
    PRIMARY KEY (id),
    KEY idx_user_type (user_id, record_type),
    KEY idx_create_time (create_time)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '学习记录流水表';

-- 用户自定义模型设置表（B7 设置页：模型名 / API 地址 / API Key）
CREATE TABLE IF NOT EXISTS `model_setting` (
    user_id     BIGINT       NOT NULL COMMENT '用户ID',
    model       VARCHAR(64)  DEFAULT NULL COMMENT '用户选用的模型名',
    base_url    VARCHAR(255) DEFAULT NULL COMMENT '模型 API 地址（OpenAI 兼容）',
    api_key     VARCHAR(512) DEFAULT NULL COMMENT 'API Key（AES-GCM 加密后存储）',
    update_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '用户自定义模型设置';

-- 回答反馈（有用 / 无用、引用纠错、badcase 池）
CREATE TABLE IF NOT EXISTS `answer_feedback` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `message_id` BIGINT NOT NULL,
    `user_id` BIGINT NOT NULL,
    `rating` VARCHAR(10) NOT NULL COMMENT 'useful / useless',
    `reason` VARCHAR(255) DEFAULT NULL,
    `correction` VARCHAR(1000) DEFAULT NULL,
    `status` VARCHAR(20) NOT NULL DEFAULT 'OPEN',
    `admin_note` VARCHAR(1000) DEFAULT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_feedback_message_user` (`message_id`, `user_id`),
    KEY `idx_feedback_status` (`status`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '回答反馈与 badcase';

-- 资料收藏
CREATE TABLE IF NOT EXISTS `favorite` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `user_id` BIGINT NOT NULL,
    `doc_id` BIGINT NOT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_favorite_user_doc` (`user_id`, `doc_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '资料收藏';

-- 检索调试台样本查询
CREATE TABLE IF NOT EXISTS `rag_sample` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `user_id` BIGINT NOT NULL,
    `name` VARCHAR(80) NOT NULL,
    `query` VARCHAR(500) NOT NULL,
    `doc_ids` TEXT DEFAULT NULL,
    `config` TEXT DEFAULT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_rag_sample_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '检索调试样本查询';

-- 课程问答评测集
CREATE TABLE IF NOT EXISTS `eval_sample` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `user_id` BIGINT NOT NULL,
    `question` VARCHAR(2000) NOT NULL,
    `expected_doc_id` BIGINT DEFAULT NULL,
    `expected_keywords` TEXT DEFAULT NULL,
    `expected_answer` TEXT DEFAULT NULL,
    `answerable` TINYINT NOT NULL DEFAULT 1,
    `category` VARCHAR(50) DEFAULT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_eval_sample_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'RAG 课程问答评测集';

-- =============================================================
-- 学习社区 / 个人主页 / 默认资料库纠错（2026-12）
-- 表结构与 upgrade-2026-12-community.sql 保持一致。
-- =============================================================

CREATE TABLE IF NOT EXISTS `community_post` (
    `id`             BIGINT       NOT NULL AUTO_INCREMENT,
    `user_id`        BIGINT       NOT NULL,
    `post_type`      VARCHAR(20)  NOT NULL DEFAULT 'question' COMMENT 'question 提问 / resource 资料分享',
    `title`          VARCHAR(100) NOT NULL,
    `content`        TEXT         DEFAULT NULL,
    `doc_id`         BIGINT       DEFAULT NULL COMMENT 'resource 帖引用的个人资料ID',
    `like_count`     INT          NOT NULL DEFAULT 0,
    `comment_count`  INT          NOT NULL DEFAULT 0,
    `share_count`    INT          NOT NULL DEFAULT 0,
    `download_count` INT          NOT NULL DEFAULT 0,
    `visibility`     VARCHAR(16)  NOT NULL DEFAULT 'PUBLIC' COMMENT 'PUBLIC 所有用户可见 / PRIVATE 仅发布者本人可见',
    `create_time`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_community_post_time` (`create_time`),
    KEY `idx_community_post_type` (`post_type`),
    KEY `idx_community_post_doc` (`doc_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '学习社区帖子';

CREATE TABLE IF NOT EXISTS `community_comment` (
    `id`           BIGINT       NOT NULL AUTO_INCREMENT,
    `post_id`      BIGINT       NOT NULL,
    `user_id`      BIGINT       DEFAULT NULL COMMENT 'AI 回答为空',
    `comment_type` VARCHAR(20)  NOT NULL DEFAULT 'user' COMMENT 'user 用户回答 / ai 作者选择的AI回答',
    `content`      TEXT         NOT NULL,
    `ai_model`     VARCHAR(100) DEFAULT NULL,
    `like_count`   INT          NOT NULL DEFAULT 0,
    `create_time`  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_community_comment_post` (`post_id`, `create_time`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '学习社区评论';

CREATE TABLE IF NOT EXISTS `community_post_like` (
    `id`          BIGINT   NOT NULL AUTO_INCREMENT,
    `post_id`     BIGINT   NOT NULL,
    `user_id`     BIGINT   NOT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_community_post_like` (`post_id`, `user_id`),
    KEY `idx_community_post_like_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '社区帖子点赞';

CREATE TABLE IF NOT EXISTS `community_comment_like` (
    `id`          BIGINT   NOT NULL AUTO_INCREMENT,
    `comment_id`  BIGINT   NOT NULL,
    `user_id`     BIGINT   NOT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_community_comment_like` (`comment_id`, `user_id`),
    KEY `idx_community_comment_like_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '社区评论点赞';

CREATE TABLE IF NOT EXISTS `doc_feedback` (
    `id`          BIGINT        NOT NULL AUTO_INCREMENT,
    `doc_id`      BIGINT        NOT NULL,
    `user_id`     BIGINT        NOT NULL,
    `category`    VARCHAR(30)   NOT NULL,
    `content`     VARCHAR(1000) NOT NULL,
    `page_no`     INT           DEFAULT NULL,
    `status`      VARCHAR(20)   NOT NULL DEFAULT 'OPEN' COMMENT 'OPEN / IN_PROGRESS / RESOLVED / IGNORED',
    `admin_note`  VARCHAR(1000) DEFAULT NULL,
    `create_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_doc_feedback_status` (`status`),
    KEY `idx_doc_feedback_doc` (`doc_id`),
    KEY `idx_doc_feedback_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '默认资料库纠错反馈';

-- =============================================================
-- 内容举报与社区治理（2026-12）
-- 表结构与 upgrade-2026-12-moderation.sql 保持一致。
-- =============================================================
CREATE TABLE IF NOT EXISTS `content_report` (
    `id`             BIGINT        NOT NULL AUTO_INCREMENT,
    `reporter_id`    BIGINT        NOT NULL COMMENT '举报人用户ID',
    `target_type`    VARCHAR(16)   NOT NULL COMMENT '被举报对象：POST / COMMENT',
    `target_id`      BIGINT        NOT NULL COMMENT '帖子或评论ID',
    `target_post_id` BIGINT        DEFAULT NULL COMMENT '被举报评论所属帖子ID（帖子为自身ID）',
    `target_user_id` BIGINT        DEFAULT NULL COMMENT '被举报内容作者ID（AI 评论为空）',
    `target_title`   VARCHAR(200)  DEFAULT NULL COMMENT '被举报帖子标题（评论可为空）',
    `target_excerpt` TEXT          DEFAULT NULL COMMENT '被举报内容摘要快照',
    `reason`         VARCHAR(50)   NOT NULL COMMENT '举报理由',
    `detail`         VARCHAR(500)  DEFAULT NULL COMMENT '补充说明',
    `status`         VARCHAR(20)   NOT NULL DEFAULT 'PENDING' COMMENT 'PENDING / REMOVED / IGNORED',
    `admin_note`     VARCHAR(500)  DEFAULT NULL COMMENT '管理员处理备注',
    `handler_id`     BIGINT        DEFAULT NULL COMMENT '处理人管理员ID',
    `create_time`    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `handle_time`    DATETIME      DEFAULT NULL COMMENT '处理时间',
    PRIMARY KEY (`id`),
    KEY `idx_content_report_status` (`status`, `create_time`),
    KEY `idx_content_report_target` (`target_type`, `target_id`),
    KEY `idx_content_report_reporter` (`reporter_id`),
    KEY `idx_content_report_target_user` (`target_user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '社区内容举报记录';
