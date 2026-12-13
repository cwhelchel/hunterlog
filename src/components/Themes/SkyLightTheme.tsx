import { ThemeOptions } from "@mui/material";

// Cool blue light theme
// Large radii, pill buttons, soft shadows, sentence-case text

export const SkyLightTheme = (): ThemeOptions => ({
    palette: {
        mode: 'light',
        primary: { main: '#1565c0' },
        secondary: { main: '#8e24aa' },
        background: { default: '#eef3fa', paper: '#ffffff' },
        text: { primary: '#14213d', secondary: '#4d5b78' },
        alert: {
            main: '#F9A825',
            light: '#FBC14F',
            dark: '#B77800',
            contrastText: '#2a1b00',
        },
        timeNew: { main: '#2e7d32' },
        timeOld: { main: '#c62828' },
        timeAging: { main: '#b7791f' },
        timeBrandNew: { main: '#3fae00' },
        alertBackground: { default: '#eef3fa', paper: '#a8b8cf' },
        newRefRowBg: { main: '#25067180' },
        newRefRowBgHighlight: { main: '#9e42b0' },
        newRefBadge: { main: '#ec7a7a' },
        newBandBadge: { main: '#aacc11' },
    },
    typography: {
        fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
        h2: { fontSize: '1.75rem', fontWeight: 600, letterSpacing: '-0.025em' },
        button: { textTransform: 'none', fontWeight: 600 },
    },
    shape: {
        borderRadius: 12,
    },
    components: {
        MuiButton: {
            defaultProps: {
                disableElevation: true,
            },
            styleOverrides: {
                root: {
                    padding: '8px 22px',
                    borderRadius: 999,
                },
            },
        },
        MuiCard: {
            styleOverrides: {
                root: {
                    border: 'none',
                    boxShadow: '0 4px 20px rgba(21, 101, 192, 0.12)',
                },
            },
        },
    },
});
