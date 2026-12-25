-- =============================================================
-- 智学伴 StudyMate · RAG 毕业设计增强（2026-12）
-- 适用：已有旧版 studymate 数据库的增量升级（一次性执行）
-- 新环境可直接执行 studymate.sql（已包含这些字段和表）
-- =============================================================
USE studymate;

-- 1. 用户角色：USER / ADMIN（管理员用于反馈运营页）
ALTER TABLE `user` ADD COLUMN `role` VARCHAR(16) NOT NULL DEFAULT 'USER' AFTER `avatar`;

-- 2. 资料元数据：课程 / 章节 / 版本
ALTER TABLE `doc`
    ADD COLUMN `course` VARCHAR(100) DEFAULT NULL AFTER `file_name`,
    ADD COLUMN `chapter` VARCHAR(100) DEFAULT NULL AFTER `course`,
    ADD COLUMN `version` VARCHAR(50) DEFAULT '1.0' AFTER `chapter`,
    ADD COLUMN `update_time` DATETIME DEFAULT NULL AFTER `create_time`;

-- 3. 回答可解释字段：置信度、是否拒答、查询理解结果
ALTER TABLE `chat_message`
    ADD COLUMN `confidence` DOUBLE DEFAULT NULL AFTER `model`,
    ADD COLUMN `refused` TINYINT NOT NULL DEFAULT 0 AFTER `confidence`,
    ADD COLUMN `query_analysis` LONGTEXT DEFAULT NULL AFTER `refused`;

-- 4. 回答反馈（有用/无用、引用纠错、badcase 池）
CREATE TABLE IF NOT EXISTS `answer_feedback` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `message_id` BIGINT NOT NULL,
    `user_id` BIGINT NOT NULL,
    `rating` VARCHAR(10) NOT NULL COMMENT 'useful / useless',
    `reason` VARCHAR(255) DEFAULT NULL COMMENT '失败原因/反馈标签',
    `correction` VARCHAR(1000) DEFAULT NULL COMMENT '引用纠错或补充说明',
    `status` VARCHAR(20) NOT NULL DEFAULT 'OPEN' COMMENT 'OPEN / IN_PROGRESS / RESOLVED / IGNORED',
    `admin_note` VARCHAR(1000) DEFAULT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_feedback_message_user` (`message_id`, `user_id`),
    KEY `idx_feedback_status` (`status`),
    KEY `idx_feedback_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '回答反馈与 badcase';

-- 5. 资料收藏
CREATE TABLE IF NOT EXISTS `favorite` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `user_id` BIGINT NOT NULL,
    `doc_id` BIGINT NOT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_favorite_user_doc` (`user_id`, `doc_id`),
    KEY `idx_favorite_doc` (`doc_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '资料收藏';

-- 6. 检索调试台保存的样本查询
CREATE TABLE IF NOT EXISTS `rag_sample` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `user_id` BIGINT NOT NULL,
    `name` VARCHAR(80) NOT NULL,
    `query` VARCHAR(500) NOT NULL,
    `doc_ids` TEXT DEFAULT NULL COMMENT 'JSON 数组',
    `config` TEXT DEFAULT NULL COMMENT 'JSON：topK/rrfK/权重/开关',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_rag_sample_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '检索调试样本查询';

-- 7. 课程问答评测集
CREATE TABLE IF NOT EXISTS `eval_sample` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `user_id` BIGINT NOT NULL,
    `question` VARCHAR(2000) NOT NULL,
    `expected_doc_id` BIGINT DEFAULT NULL,
    `expected_keywords` TEXT DEFAULT NULL COMMENT 'JSON 数组',
    `expected_answer` TEXT DEFAULT NULL,
    `answerable` TINYINT NOT NULL DEFAULT 1 COMMENT '1 有答案 / 0 无答案（拒答样本）',
    `category` VARCHAR(50) DEFAULT NULL,
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_eval_sample_user` (`user_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'RAG 课程问答评测集';

-- 8. 已有演示账号设为管理员（仅影响本地演示数据）
UPDATE `user` SET `role` = 'ADMIN' WHERE `username` = 'zhixue_demo1';

-- 9. 为已有演示资料补充课程/章节元数据（按文件名匹配，不依赖固定 ID）
UPDATE `doc` SET `course` = '计算机组成原理', `chapter` = '第二章 Cache' WHERE `file_name` LIKE '机组%' AND (`course` IS NULL OR `course` = '');
UPDATE `doc` SET `course` = '考研政治', `chapter` = '中国近现代史纲要' WHERE `file_name` LIKE '%史纲%' AND (`course` IS NULL OR `course` = '');
UPDATE `doc` SET `course` = '数据结构', `chapter` = '第一章 绪论' WHERE `file_name` LIKE '核心背诵%' AND (`course` IS NULL OR `course` = '');
UPDATE `doc` SET `course` = '计算机网络', `chapter` = '传输层' WHERE `file_name` LIKE '计算机网络%' AND (`course` IS NULL OR `course` = '');
UPDATE `doc` SET `version` = '1.0' WHERE `version` IS NULL OR `version` = '';
