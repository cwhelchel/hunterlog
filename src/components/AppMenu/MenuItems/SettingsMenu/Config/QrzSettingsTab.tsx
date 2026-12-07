import * as React from 'react';
import { Alert, Divider, FormControlLabel, Stack, TextField } from '@mui/material';
import { useConfigContext } from './ConfigContextProvider';
import { useMessageQueue } from '../../../../MessageContext';
import { showInfoToast } from '../../../../Utilities/util';

const KEY = 'QRZ_PW_SET'

export default function QrzSettingsTab() {
    const { config, setConfig } = useConfigContext();
    const { addMessage } = useMessageQueue();
    const [isPwSet, setIsPwSet] = React.useState(() => {
        const valStr = window.localStorage.getItem(KEY) || '0';
        const val = parseInt(valStr);
        return val == 1 ? true : false;
    });
    const [password, setPassword] = React.useState<string | null>(null);

    return (
        <Stack direction={'column'} spacing={1}>

            <p className="modal-config-text">
                Enter your qrz login information and HL will use it do lookup
                activator info for activators who do not have a POTA account.
            </p>


            <Alert severity='info'>
                The password field is a one-way write. You cannot see its
                contents here. It will be stored securely in your operating
                systems keyring.
            </Alert>

            <Divider aria-hidden="true" />

            <Stack direction={'row'} gap={1}>
                <FormControlLabel label="QRZ.COM Username"
                    labelPlacement='start'
                    style={{ width: "100%", marginLeft: '10px', marginRight: '10px' }}
                    control={
                        <TextField
                            value={config?.qrz_username}
                            onChange={(e) => {
                                setConfig({ ...config, qrz_username: e.target.value });
                            }} />
                    } />
                <FormControlLabel label="QRZ.COM Password"
                    labelPlacement='start'
                    style={{
                        width: "100%", marginLeft: '10px', marginRight: '10px'
                    }}
                    control={
                        <TextField
                            type='password'
                            value={password}
                            onBlur={(e) => {
                                // uses keyring in backend to store pw
                                let newPw = null;
                                if (e.target.value.length !== 0) {
                                    newPw = e.target.value;
                                    window.localStorage.setItem(KEY, '1');
                                    setIsPwSet(true);
                                    setPassword(newPw);
                                }
                                else {
                                    const doIt = window.confirm('HL is about to clear the QRZ.com password from the keyring. Do you want to proceed?');
                                    if (doIt) {
                                        window.localStorage.setItem(KEY, '0');
                                        setIsPwSet(false);
                                        setPassword(null);
                                    }
                                    else {
                                        return; // before backend call
                                    }
                                }
                                window.pywebview.api.store_qrz_password(
                                    config?.qrz_username,
                                    newPw
                                );
                                showInfoToast('qrz.com password set', addMessage);
                            }} />
                    } />
            </Stack>

            {isPwSet ? (
                <Alert severity='info'>
                    Password has been set.
                </Alert>
            ) : (
                <Alert severity='warning'>
                    Password cleared. QRZ lookups will be disabled.
                </Alert>
            )}

        </Stack>
    );
}
