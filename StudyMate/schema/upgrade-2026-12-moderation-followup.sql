-- =============================================================
-- 智学伴 StudyMate · 帖子可见性、举报内容追溯（2026-12）
-- 本脚本为一次性增量迁移；本机执行后无需重复执行。
-- =============================================================
USE studymate;

ALTER TABLE `community_post`
    ADD COLUMN `visibility` VARCHAR(16) NOT NULL DEFAULT 'PUBLIC'
        COMMENT 'PUBLIC 所有用户可见 / PRIVATE 仅发布者本人可见' AFTER `download_count`;

ALTER TABLE `content_report`
    ADD COLUMN `target_post_id` BIGINT DEFAULT NULL
        COMMENT '被举报评论所属帖子ID（帖子为自身ID）' AFTER `target_id`,
    MODIFY COLUMN `target_excerpt` TEXT DEFAULT NULL COMMENT '被举报内容摘要快照';

-- 回填已有举报的可追溯帖子ID
UPDATE `content_report` r
    JOIN `community_comment` c ON r.target_type = 'COMMENT' AND r.target_id = c.id
    SET r.target_post_id = c.post_id
    WHERE r.target_post_id IS NULL;
UPDATE `content_report`
    SET target_post_id = target_id
    WHERE target_type = 'POST' AND target_post_id IS NULL;
