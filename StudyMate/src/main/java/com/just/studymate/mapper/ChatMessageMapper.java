package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.ChatMessage;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface ChatMessageMapper {

    void insert(ChatMessage message);

    List<ChatMessage> listBySessionAsc(Long sessionId);

    List<ChatMessage> listRecent(@Param("sessionId") Long sessionId, @Param("limit") Integer limit);

    @Select("select * from chat_message where id=#{id}")
    ChatMessage getById(Long id);

    void deleteBySession(Long sessionId);
}
