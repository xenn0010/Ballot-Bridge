// OpenClaw Client - Connects frontend to OpenClaw backend via WebSocket
// Gives OpenClaw full control over the dashboard

export interface OpenClawCommand {
    type: string;
    [key: string]: any;
}

export interface ChatMessage {
    role: 'user' | 'assistant';
    content: string;
    timestamp: Date;
}

type CommandHandler = (command: OpenClawCommand) => void;

class OpenClawClient {
    private ws: WebSocket | null = null;
    private clientId: string;
    private reconnectAttempts = 0;
    private maxReconnectAttempts = 5;
    private reconnectDelay = 1000;
    private commandHandlers: Map<string, CommandHandler[]> = new Map();
    private messageQueue: any[] = [];
    private isConnected = false;
    private serverUrl: string;

    constructor() {
        this.clientId = this.generateClientId();
        this.serverUrl = import.meta.env.VITE_OPENCLAW_URL || 'ws://localhost:8000';
    }

    private generateClientId(): string {
        return `web_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }

    connect(): Promise<void> {
        return new Promise((resolve, reject) => {
            try {
                const wsUrl = `${this.serverUrl}/ws/${this.clientId}`;
                this.ws = new WebSocket(wsUrl);

                this.ws.onopen = () => {
                    console.log('[OpenClaw] Connected to backend');
                    this.isConnected = true;
                    this.reconnectAttempts = 0;
                    this.flushMessageQueue();
                    resolve();
                };

                this.ws.onmessage = (event) => {
                    try {
                        const command = JSON.parse(event.data) as OpenClawCommand;
                        this.handleCommand(command);
                    } catch (e) {
                        console.error('[OpenClaw] Failed to parse message:', e);
                    }
                };

                this.ws.onclose = () => {
                    console.log('[OpenClaw] Disconnected');
                    this.isConnected = false;
                    this.attemptReconnect();
                };

                this.ws.onerror = (error) => {
                    console.error('[OpenClaw] WebSocket error:', error);
                    reject(error);
                };
            } catch (error) {
                reject(error);
            }
        });
    }

    private attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`[OpenClaw] Reconnecting... attempt ${this.reconnectAttempts}`);
            setTimeout(() => this.connect(), this.reconnectDelay * this.reconnectAttempts);
        }
    }

    private flushMessageQueue() {
        while (this.messageQueue.length > 0 && this.isConnected) {
            const message = this.messageQueue.shift();
            this.ws?.send(JSON.stringify(message));
        }
    }

    private handleCommand(command: OpenClawCommand) {
        console.log('[OpenClaw] Received command:', command.type);
        const handlers = this.commandHandlers.get(command.type) || [];
        handlers.forEach(handler => handler(command));

        const allHandlers = this.commandHandlers.get('*') || [];
        allHandlers.forEach(handler => handler(command));
    }

    on(commandType: string, handler: CommandHandler) {
        if (!this.commandHandlers.has(commandType)) {
            this.commandHandlers.set(commandType, []);
        }
        this.commandHandlers.get(commandType)!.push(handler);
    }

    off(commandType: string, handler: CommandHandler) {
        const handlers = this.commandHandlers.get(commandType);
        if (handlers) {
            const index = handlers.indexOf(handler);
            if (index > -1) {
                handlers.splice(index, 1);
            }
        }
    }

    async chat(message: string, userId: string = 'web_user'): Promise<string> {
        return new Promise((resolve, reject) => {
            if (!this.isConnected) {
                this.httpChat(message, userId).then(resolve).catch(reject);
                return;
            }

            const responseHandler = (command: OpenClawCommand) => {
                if (command.type === 'CHAT_RESPONSE') {
                    this.off('CHAT_RESPONSE', responseHandler);
                    resolve(command.message);
                }
            };

            this.on('CHAT_RESPONSE', responseHandler);

            this.send({
                type: 'CHAT',
                message,
                user_id: userId
            });

            setTimeout(() => {
                this.off('CHAT_RESPONSE', responseHandler);
                reject(new Error('Chat timeout'));
            }, 30000);
        });
    }

    private async httpChat(message: string, userId: string): Promise<string> {
        const httpUrl = this.serverUrl.replace('ws://', 'http://').replace('wss://', 'https://');
        const response = await fetch(`${httpUrl}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                user_id: userId,
                client_id: this.clientId
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        return data.response;
    }

    updateState(state: Record<string, any>) {
        this.send({
            type: 'STATE_UPDATE',
            state
        });
    }

    private send(data: any) {
        if (this.isConnected && this.ws) {
            this.ws.send(JSON.stringify(data));
        } else {
            this.messageQueue.push(data);
        }
    }

    async contactCandidate(
        candidateName: string,
        subject: string,
        message: string,
        method: 'email' | 'fax',
        senderName: string,
        senderEmail?: string,
        senderAddress?: string
    ): Promise<{ success: boolean; message?: string; error?: string }> {
        const httpUrl = this.serverUrl.replace('ws://', 'http://').replace('wss://', 'https://');
        const response = await fetch(`${httpUrl}/contact`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                candidate_name: candidateName,
                subject,
                message,
                method,
                sender_name: senderName,
                sender_email: senderEmail,
                sender_address: senderAddress
            })
        });

        return response.json();
    }

    async getCandidateContact(candidateName: string): Promise<{
        email?: string;
        phone?: string;
        fax?: string;
        office?: string;
        website?: string;
    } | null> {
        const httpUrl = this.serverUrl.replace('ws://', 'http://').replace('wss://', 'https://');
        try {
            const response = await fetch(`${httpUrl}/candidates/${encodeURIComponent(candidateName)}/contact`);
            if (!response.ok) return null;
            const data = await response.json();
            return data.contact;
        } catch {
            return null;
        }
    }

    async getFECData(candidateId: string, cycle: number = 2024): Promise<any> {
        const httpUrl = this.serverUrl.replace('ws://', 'http://').replace('wss://', 'https://');
        const response = await fetch(`${httpUrl}/fec/candidate/${candidateId}?cycle=${cycle}`);
        if (!response.ok) throw new Error(`FEC API error: ${response.status}`);
        return response.json();
    }

    disconnect() {
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
        this.isConnected = false;
    }

    get connected(): boolean {
        return this.isConnected;
    }

    get id(): string {
        return this.clientId;
    }
}

export const openclawClient = new OpenClawClient();

export function useOpenClaw() {
    return openclawClient;
}
