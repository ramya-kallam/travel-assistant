import axios from 'axios';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Alert, Button, ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { API_BASE_URL } from './config/config';

const INTERESTS = ['Beaches', 'Food', 'Culture', 'Adventure', 'History', 'Nature', 'Shopping', 'Nightlife', 'Art', 'Architecture'];
const BUDGET_OPTIONS = ['Budget', 'Mid-range', 'Luxury'];
const TRAVEL_STYLES = ['Solo', 'Couple', 'Family', 'Group'];

export default function RegisterScreen() {
    const router = useRouter();
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');

    const [selectedInterests, setSelectedInterests] = useState([]);
    const [budget, setBudget] = useState('');
    const [travelStyle, setTravelStyle] = useState('');

    const [errorMsg, setErrorMsg] = useState('');

    const toggleInterest = (interest) => {
        if (selectedInterests.includes(interest)) {
            setSelectedInterests(selectedInterests.filter(i => i !== interest));
        } else {
            if (selectedInterests.length >= 5) {
                Alert.alert("Limit Reached", "You can select up to 5 interests.");
                return;
            }
            setSelectedInterests([...selectedInterests, interest]);
        }
    };

    const handleRegister = async () => {
        try {
            if (!name || !email || !password) {
                setErrorMsg("Name, Email, and Password are required.");
                return;
            }

            await axios.post(`${API_BASE_URL}/register`, {
                name,
                email,
                password,
                interests: selectedInterests,
                budget_preference: budget,
                travel_style: travelStyle
            });
            Alert.alert("Success", "Registration successful! Please log in.");

            if (router.canGoBack()) {
                router.back();
            } else {
                router.replace('/');
            }
        } catch (err) {
            console.error("Registration error:", err);
            const detail = err.response?.data?.detail;
            setErrorMsg(typeof detail === 'string' ? detail : 'Registration failed. Try a different email.');
        }
    };

    const renderChip = (label, isSelected, onPress) => (
        <TouchableOpacity
            key={label}
            style={[styles.chip, isSelected && styles.chipSelected]}
            onPress={onPress}
        >
            <Text style={[styles.chipText, isSelected && styles.chipTextSelected]}>{label}</Text>
        </TouchableOpacity>
    );

    return (
        <ScrollView contentContainerStyle={styles.container}>
            <Text style={styles.header}>Create an Account</Text>
            {errorMsg ? <Text style={styles.error}>{errorMsg}</Text> : null}

            <TextInput style={styles.input} placeholder="Full Name" value={name} onChangeText={setName} />
            <TextInput style={styles.input} placeholder="Email" autoCapitalize="none" value={email} onChangeText={setEmail} keyboardType="email-address" />
            <TextInput style={styles.input} placeholder="Password" secureTextEntry value={password} onChangeText={setPassword} />

            <Text style={styles.sectionTitle}>Travel Interests (Up to 5)</Text>
            <View style={styles.chipContainer}>
                {INTERESTS.map(interest => renderChip(interest, selectedInterests.includes(interest), () => toggleInterest(interest)))}
            </View>

            <Text style={styles.sectionTitle}>Budget Preference</Text>
            <View style={styles.chipContainer}>
                {BUDGET_OPTIONS.map(opt => renderChip(opt, budget === opt, () => setBudget(opt)))}
            </View>

            <Text style={styles.sectionTitle}>Travel Style</Text>
            <View style={styles.chipContainer}>
                {TRAVEL_STYLES.map(style => renderChip(style, travelStyle === style, () => setTravelStyle(style)))}
            </View>

            <View style={styles.buttonContainer}>
                <Button title="Register" onPress={handleRegister} />
            </View>

            <TouchableOpacity onPress={() => {
                if (router.canGoBack()) {
                    router.back();
                } else {
                    router.replace('/');
                }
            }} style={styles.linkButton}>
                <Text style={styles.linkText}>Already have an account? Log In</Text>
            </TouchableOpacity>
        </ScrollView>
    );
}

const styles = StyleSheet.create({
    container: { padding: 24, paddingBottom: 40, flexGrow: 1, justifyContent: 'center', backgroundColor: '#fff' },
    header: { fontSize: 28, fontWeight: 'bold', marginBottom: 24, textAlign: 'center' },
    input: { borderWidth: 1, borderColor: '#ccc', padding: 12, marginBottom: 16, borderRadius: 8, fontSize: 16 },
    error: { color: 'red', marginBottom: 12, textAlign: 'center' },
    sectionTitle: { fontSize: 18, fontWeight: '600', marginTop: 12, marginBottom: 8 },
    chipContainer: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 16 },
    chip: { paddingHorizontal: 16, paddingVertical: 8, borderRadius: 20, backgroundColor: '#f0f0f0', marginRight: 8, marginBottom: 8, borderWidth: 1, borderColor: '#e0e0e0' },
    chipSelected: { backgroundColor: '#007bff', borderColor: '#007bff' },
    chipText: { color: '#333', fontSize: 14 },
    chipTextSelected: { color: '#fff', fontWeight: 'bold' },
    buttonContainer: { marginTop: 24, marginBottom: 16 },
    linkButton: { alignItems: 'center', padding: 10 },
    linkText: { color: '#007bff', fontSize: 16, marginTop: 10 }
});