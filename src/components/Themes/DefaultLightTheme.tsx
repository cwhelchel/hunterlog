import { ThemeOptions } from "@mui/material"

export const DefaultLightTheme = (): ThemeOptions => ({
    palette: {
        mode: 'light',
        primary: { main: '#305c3e', },
        secondary: { main: '#650b49' },
        // background: { default: '#000000', paper: '#121212' },
        //text: { primary: '#f8fafc', secondary: '#94a3b8' },
        alert: {
            main: '#aa9a0d',
            light: '#E9DB5D',
            dark: '#A29415',
            contrastText: '#242105',
        },
        timeNew: { main: '#008000' },
        timeOld: { main: '#b22222' },
        timeAging: { main: '#daa520' },
        timeBrandNew: { main: '#0a910a' },
        alertBackground: { default: '#b4ceac', paper: '#468b4c' },
        newRefRowBg: { main: '#25067180' },
        newRefRowBgHighlight: { main: '#9e42b0' },
        newRefBadge: { main: '#ec7a7a' },
        newBandBadge: { main: '#aacc11' },
    },
    typography: {
        fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
        h2: { fontSize: '1.75rem', fontWeight: 500, letterSpacing: '-0.02em' },
        button: { textTransform: 'uppercase', fontWeight: 600 }, // Disables default ALL CAPS
    },
    shape: {
        borderRadius: 10, // Modern rounded corners across buttons, cards, and inputs
    },
    components: {
        MuiButton: {
            defaultProps: {
                disableElevation: true, // Removes heavy default Material shadows
            },
            styleOverrides: {
                root: {
                    padding: '8px 18px',
                },
            },
        },
        MuiCard: {
            styleOverrides: {
                root: ({ theme }) => ({
                    border: `1px solid ${theme.palette.divider}`,
                    boxShadow: 'none', // Clean, flat SaaS aesthetic
                }),
            },
        },
    },
});