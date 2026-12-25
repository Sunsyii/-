package com.just.studymate.service;

import com.just.studymate.pojo.dto.ModelSettingDTO;
import com.just.studymate.pojo.entity.ModelSetting;
import com.just.studymate.pojo.vo.ModelSettingVO;

import java.util.Map;

public interface ModelSettingService {

    /**
     * 解析「本次调用」要用的模型与连接：请求里指定了模型就用请求的，
     * 否则用用户设置里的模型；连接（地址/密钥）只来自用户设置。
     * 返回对象永不为 null，字段为 null 表示交给 Python 用 .env 默认值。
     */
    ModelSetting resolve(Long userId, String requestedModel);

    /** 设置页回显（密钥只给掩码）。 */
    ModelSettingVO getVO(Long userId);

    /** 保存设置；apiKey 留空表示沿用已保存的密钥。 */
    ModelSettingVO save(Long userId, ModelSettingDTO dto);

    /** 恢复系统默认（删除个人配置）。 */
    ModelSettingVO reset(Long userId);

    /** 用当前（或提交的）配置做一次真实的连通性测试。 */
    Map<String, Object> test(Long userId, ModelSettingDTO dto);
}
