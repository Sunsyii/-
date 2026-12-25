-- =====================================================================
-- 已有数据库升级脚本：chat_message 增加「模型」列
-- 背景：提问界面支持切换模型后，回答需要记录实际调用的模型并展示。
-- 说明：全新初始化的库直接用 schema/studymate.sql（已包含该列），无需执行本文件。
-- 执行：mysql -uroot -p studymate < schema/upgrade-2026-11-chat-message-model.sql
-- 若提示 Duplicate column name 'model'，说明已经加过，忽略即可。
-- =====================================================================
ALTER TABLE `chat_message`
    ADD COLUMN `model` VARCHAR(64) DEFAULT NULL COMMENT '生成该回答所用模型（仅 assistant 有值）' AFTER `knowledge_points`;
