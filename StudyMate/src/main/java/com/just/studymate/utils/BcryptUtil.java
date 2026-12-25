package com.just.studymate.utils;

import org.mindrot.jbcrypt.BCrypt;

public class BcryptUtil {

    private static final int DEFAULT_COST = 10;

    public static String encodePassword(String password) {
        return BCrypt.hashpw(password, BCrypt.gensalt(DEFAULT_COST));
    }

    public static boolean matches(String password, String hashedPassword) {
        return BCrypt.checkpw(password, hashedPassword);
    }
}
