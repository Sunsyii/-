package com.just.studymate.controller;

import com.just.studymate.pojo.dto.PasswordEditDTO;
import com.just.studymate.pojo.dto.UserLoginDTO;
import com.just.studymate.pojo.dto.UserProfileUpdateDTO;
import com.just.studymate.pojo.dto.UserRegisterDTO;
import com.just.studymate.pojo.vo.UserProfileVO;
import com.just.studymate.pojo.vo.UserVO;
import com.just.studymate.result.Result;
import com.just.studymate.service.UserService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/user")
@Slf4j
public class UserController {

    @Autowired
    private UserService userService;

    @PostMapping("/register")
    public Result<UserVO> register(@RequestBody UserRegisterDTO userRegisterDTO) {
        log.info("用户注册：{}", userRegisterDTO);
        return Result.success(userService.register(userRegisterDTO));
    }

    @PostMapping("/login")
    public Result<UserVO> login(@RequestBody UserLoginDTO userLoginDTO) {
        log.info("用户登录：{}", userLoginDTO);
        return Result.success(userService.login(userLoginDTO));
    }

    @GetMapping("/profile")
    public Result<UserProfileVO> profile() {
        return Result.success(userService.getProfile());
    }

    @PutMapping("/profile")
    public Result<UserProfileVO> updateProfile(@RequestBody UserProfileUpdateDTO userProfileUpdateDTO) {
        log.info("修改个人信息：{}", userProfileUpdateDTO);
        return Result.success(userService.updateProfile(userProfileUpdateDTO));
    }

    /** 上传头像：multipart 字段名 file，支持 JPG/PNG/WebP/GIF，≤ 2MB。 */
    @PostMapping("/avatar")
    public Result<UserProfileVO> uploadAvatar(@RequestParam("file") MultipartFile file) {
        log.info("上传头像：{}（{} 字节）", file == null ? null : file.getOriginalFilename(), file == null ? 0 : file.getSize());
        return Result.success(userService.uploadAvatar(file));
    }

    @PutMapping("/password")
    public Result editPassword(@RequestBody PasswordEditDTO passwordEditDTO) {
        log.info("修改密码");
        userService.editPassword(passwordEditDTO);
        return Result.success();
    }
}
