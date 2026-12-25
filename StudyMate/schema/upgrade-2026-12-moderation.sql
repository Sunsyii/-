-- =============================================================
-- 智学伴 StudyMate · 社区内容举报、管理员审核与用户封禁（2026-12）
-- 本脚本为一次性增量迁移；本机执行后无需重复执行。
-- =============================================================
USE studymate;

-- 用户封禁状态：登录与鉴权时检查
ALTER TABLE `user`
    ADD COLUMN `banned` TINYINT NOT NULL DEFAULT 0 COMMENT '是否封禁：0否 1是' AFTER `role`;

-- 社区内容举报：帖子 / 评论
CREATE TABLE IF NOT EXISTS `content_report` (
    `id`             BIGINT        NOT NULL AUTO_INCREMENT,
    `reporter_id`    BIGINT        NOT NULL COMMENT '举报人用户ID',
    `target_type`    VARCHAR(16)   NOT NULL COMMENT '被举报对象：POST / COMMENT',
    `target_id`      BIGINT        NOT NULL COMMENT '帖子或评论ID',
    `target_user_id` BIGINT        DEFAULT NULL COMMENT '被举报内容作者ID（AI 评论为空）',
    `target_title`   VARCHAR(200)  DEFAULT NULL COMMENT '被举报帖子标题（评论可为空）',
    `target_excerpt` VARCHAR(500)  DEFAULT NULL COMMENT '被举报内容摘要快照',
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
