-- =============================================================
-- 智学伴 StudyMate · 学习社区、个人主页与资料纠错（2026-12）
-- 本脚本为一次性增量迁移；本机已执行，无需重复执行。
-- =============================================================
USE studymate;

-- 社区帖子：提问帖 / 个人资料分享帖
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
    `create_time`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_community_post_time` (`create_time`),
    KEY `idx_community_post_type` (`post_type`),
    KEY `idx_community_post_doc` (`doc_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '学习社区帖子';

-- 社区评论：用户回答 / 作者选择的 AI 回答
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

-- 帖子点赞
CREATE TABLE IF NOT EXISTS `community_post_like` (
    `id`          BIGINT   NOT NULL AUTO_INCREMENT,
    `post_id`     BIGINT   NOT NULL,
    `user_id`     BIGINT   NOT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_community_post_like` (`post_id`, `user_id`),
    KEY `idx_community_post_like_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '社区帖子点赞';

-- 评论点赞
CREATE TABLE IF NOT EXISTS `community_comment_like` (
    `id`          BIGINT   NOT NULL AUTO_INCREMENT,
    `comment_id`  BIGINT   NOT NULL,
    `user_id`     BIGINT   NOT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_community_comment_like` (`comment_id`, `user_id`),
    KEY `idx_community_comment_like_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '社区评论点赞';

-- 默认共享资料库的用户纠错反馈
CREATE TABLE IF NOT EXISTS `doc_feedback` (
    `id`          BIGINT       NOT NULL AUTO_INCREMENT,
    `doc_id`      BIGINT       NOT NULL,
    `user_id`     BIGINT       NOT NULL,
    `category`    VARCHAR(30)  NOT NULL,
    `content`     VARCHAR(1000) NOT NULL,
    `page_no`     INT          DEFAULT NULL,
    `status`      VARCHAR(20)  NOT NULL DEFAULT 'OPEN' COMMENT 'OPEN / IN_PROGRESS / RESOLVED / IGNORED',
    `admin_note`  VARCHAR(1000) DEFAULT NULL,
    `create_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_doc_feedback_status` (`status`),
    KEY `idx_doc_feedback_doc` (`doc_id`),
    KEY `idx_doc_feedback_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '默认资料库纠错反馈';
