-- =====================================================================
-- 已有数据库升级脚本：用户自定义模型设置（2026-11）
-- 背景：设置页允许用户填写自己的「模型名 + API 地址 + API Key」。
-- 说明：全新初始化的库直接用 schema/studymate.sql（已包含该表），无需执行本文件。
-- 执行：mysql -uroot -p studymate < schema/upgrade-2026-11-model-setting.sql
-- 若提示 Table 'model_setting' already exists，说明已经建过，忽略即可。
-- =====================================================================
CREATE TABLE IF NOT EXISTS `model_setting` (
    user_id     BIGINT       NOT NULL COMMENT '用户ID',
    model       VARCHAR(64)  DEFAULT NULL COMMENT '用户选用的模型名',
    base_url    VARCHAR(255) DEFAULT NULL COMMENT '模型 API 地址（OpenAI 兼容）',
    api_key     VARCHAR(512) DEFAULT NULL COMMENT 'API Key（AES-GCM 加密后存储）',
    update_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '用户自定义模型设置';
