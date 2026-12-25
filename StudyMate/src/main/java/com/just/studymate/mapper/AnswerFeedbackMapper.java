package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.AnswerFeedback;
import com.just.studymate.pojo.vo.FeedbackVO;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

import java.util.List;

public interface AnswerFeedbackMapper {

    @Insert("insert into answer_feedback(message_id, user_id, rating, reason, correction, status, create_time, update_time) " +
            "values(#{messageId}, #{userId}, #{rating}, #{reason}, #{correction}, #{status}, #{createTime}, #{updateTime}) " +
            "on duplicate key update rating=values(rating), reason=values(reason), correction=values(correction), " +
            "status='OPEN', admin_note=null, update_time=now()")
    void upsert(AnswerFeedback feedback);

    @Select("select * from answer_feedback where message_id=#{messageId} and user_id=#{userId}")
    AnswerFeedback getByMessageAndUser(@Param("messageId") Long messageId, @Param("userId") Long userId);

    @Select("select * from answer_feedback where id=#{id}")
    AnswerFeedback getById(Long id);

    @Select("select f.id, f.message_id as messageId, f.user_id as userId, u.username, u.nickname, " +
            "f.rating, f.reason, f.correction, f.status, f.admin_note as adminNote, " +
            "f.create_time as createTime, f.update_time as updateTime, " +
            "m.session_id as sessionId, m.content as answer, m.model, " +
            "(select m2.content from chat_message m2 where m2.session_id = m.session_id and m2.id < m.id " +
            " and m2.role='user' order by m2.id desc limit 1) as question " +
            "from answer_feedback f join chat_message m on m.id=f.message_id " +
            "left join user u on u.id=f.user_id " +
            "order by f.create_time desc limit #{limit}")
    List<FeedbackVO> listAdmin(@Param("limit") Integer limit);

    @Update("update answer_feedback set status=#{status}, admin_note=#{adminNote}, update_time=now() where id=#{id}")
    void updateStatus(@Param("id") Long id, @Param("status") String status, @Param("adminNote") String adminNote);
}
