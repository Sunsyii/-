package com.just.studymate.service;

import com.just.studymate.pojo.dto.PasswordEditDTO;
import com.just.studymate.pojo.dto.UserLoginDTO;
import com.just.studymate.pojo.dto.UserProfileUpdateDTO;
import com.just.studymate.pojo.dto.UserRegisterDTO;
import com.just.studymate.pojo.vo.UserProfileVO;
import com.just.studymate.pojo.vo.UserVO;
import org.springframework.web.multipart.MultipartFile;

public interface UserService {

    UserVO register(UserRegisterDTO userRegisterDTO);

    UserVO login(UserLoginDTO userLoginDTO);

    UserProfileVO getProfile();

    UserProfileVO updateProfile(UserProfileUpdateDTO userProfileUpdateDTO);

    /** 上传/更换头像（图片文件），返回更新后的个人信息。 */
    UserProfileVO uploadAvatar(MultipartFile file);

    void editPassword(PasswordEditDTO passwordEditDTO);
}
