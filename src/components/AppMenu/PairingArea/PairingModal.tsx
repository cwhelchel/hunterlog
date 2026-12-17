import { Box, Button, Divider, Link, Stack, Typography } from "@mui/material";
import React from "react";
import { useMessageQueue } from "../../MessageContext";
import { checkApiResponse2 } from "../../Utilities/util";
import HlModal2 from "../../Common/HlModal";

export interface PairingModalProps {
    isOpen: boolean;
    onClose: () => void;
    pairingCode: string;
}

export default function PairingModal({ isOpen, onClose, pairingCode }: PairingModalProps) {
    const { addMessage } = useMessageQueue();

    const [url, setUrl] = React.useState('');
    const [qrCode, setQrCode] = React.useState('');

    function initState() {
        const x = window.pywebview.api.extras.get_pairing_qr_code();
        x.then((x: string) => {
            const resp = checkApiResponse2(x, addMessage);
            if (resp.success) {
                const url = resp.url;
                const qr = resp.qr_code;

                setUrl(url);
                setQrCode(`data:image/png;base64,${qr}`);

                console.log(qr);
            }
        });

    }
    React.useEffect(() => {
        if (window.pywebview !== undefined && window.pywebview.api !== null) {
            initState();
        }
        else {
            window.addEventListener('pywebviewready', initState);
        }
    }, []);

    return (
        <HlModal2
            isOpen={isOpen}
            onClose={onClose}
            title='Mobile Server · Pairing Information'
            id='pairing-modal'
            contentStyle={{ width: '100%', maxWidth: 800 }}>

            <Divider>QR CODE</Divider>

            <Typography variant="body2">
                You can scan the code below with your mobile phone to bring up your phones
                browser. Make sure the code is entered and click the Pair button. Hunterlog will
                now remember that device and it will be authorized to use the Hunterlog
                remotely.
            </Typography>

            <Stack direction={'column'} spacing={2} sx={{
                alignItems: 'center',
            }} useFlexGap>
                <Box
                    component="img"
                    src={qrCode}
                    alt="QR Code"
                    sx={{
                        alignContent: 'center',
                        width: '50%',
                        height: 'auto',
                        borderRadius: 1,
                        // Ensures crisp edges when scaled
                        imageRendering: 'pixelated',
                    }}
                />
                <Typography variant="h4">
                    <Link
                        href={url} target="_blank" rel="noreferrer"
                        sx={{
                            '&:visited': { color: 'primary.main' }
                        }}>
                        {pairingCode}
                    </Link>
                </Typography>
            </Stack>


            <Stack direction={'row'} spacing={1} sx={{ 'align-items': 'stretch', 'justify-content': 'space-evenly' }} useFlexGap>
                <Button fullWidth variant='contained' onClick={onClose}>Close</Button>
            </Stack>
        </HlModal2>
    );
}