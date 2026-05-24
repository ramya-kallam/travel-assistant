import axios from 'axios';
import { useRouter } from 'expo-router';
import 'expo-router/entry';
import { useState } from 'react';
import { Button, StyleSheet, Text, TextInput, View } from 'react-native';
import { API_BASE_URL } from './config/config';

export default function LoginScreen() {
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const handleLogin = async () => {
    console.log("Login attempt with", email);
    try {
      console.log("Sending login request to", `${API_BASE_URL}/login`);
      const res = await axios.post(`${API_BASE_URL}/login`, { email, password });
      console.log("Raw login response:", res.data);

      const userId = res.data.user_id;
      if (!userId) {
        setErrorMsg('Login succeeded but user id missing from response.');
        return;
      }

      console.log("Login successful, user ID:", userId);

      router.push({
        pathname: '/HomeScreen',
        params: { userId },
      });
    } catch (err) {
      console.error("Login error:", err);
      setErrorMsg('Login failed. Try again.');
    }
  };

  const handleRegisterNav = () => {
    router.push('/screens/RegisterScreen');
  };

  return (
    <View style={styles.container}>
      <Text style={styles.header}>Travel Assistant - Login</Text>
      {errorMsg ? <Text style={styles.error}>{errorMsg}</Text> : null}
      <TextInput
        style={styles.input}
        placeholder="Email"
        autoCapitalize="none"
        value={email}
        onChangeText={setEmail}
      />
      <TextInput
        style={styles.input}
        placeholder="Password"
        secureTextEntry
        value={password}
        onChangeText={setPassword}
      />
      <View style={{ marginBottom: 12 }}>
        <Button title="Log In" onPress={handleLogin} />
      </View>
      <Button title="Don't have an account? Register" onPress={handleRegisterNav} color="#666" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { padding: 32, flex: 1, justifyContent: 'center' },
  header: { fontSize: 22, fontWeight: 'bold', marginBottom: 24 },
  input: { 
    borderWidth: 1, 
    borderColor: '#ccc', 
    padding: 8, 
    marginBottom: 12,
    borderRadius: 4,
  },
  error: { color: 'red', marginBottom: 12 },
});
