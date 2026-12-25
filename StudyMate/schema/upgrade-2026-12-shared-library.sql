-- =============================================================
-- 智学伴 StudyMate · 默认共享资料库（2026-12）
-- 说明：doc.is_shared=0 为个人资料，1 为管理员维护、所有用户共享的默认资料库。
-- 本脚本为一次性增量迁移；本机已执行，无需重复执行。
-- =============================================================
USE studymate;

ALTER TABLE `doc`
    ADD COLUMN `is_shared` TINYINT NOT NULL DEFAULT 0
        COMMENT '0 个人资料 / 1 共享默认资料库' AFTER `user_id`,
    ADD KEY `idx_shared_status` (`is_shared`, `status`);

-- 把当前演示管理员已有的 READY 学习资料纳入默认共享资料库，便于所有用户直接体验。
UPDATE `doc` d
JOIN `user` u ON u.id = d.user_id
SET d.is_shared = 1
WHERE u.username = 'zhixue_demo1' AND d.status = 'READY';
